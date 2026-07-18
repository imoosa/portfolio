import requests
import json
import logging
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

class BSEStarAPI:
    def __init__(self):
        # BSE StAR MF API URLs
        self.base_url = os.environ.get('BSE_API_URL', 'https://bsestarmfdemo.bseindia.com')
        self.member_id = None
        self.user_id = None
        self.password = None
        self.is_authenticated = False
        self.session = None
        
    def authenticate(self, member_id, user_id, password):
        """Authenticate and store credentials for API calls"""
        self.member_id = member_id
        self.user_id = user_id
        self.password = password
        self.is_authenticated = True
        logger.info(f"✅ BSE API credentials configured for Member: {member_id}")
        return True
    
    def _get_auth_params(self):
        """Get authentication parameters for API requests"""
        return {
            "UserId": self.user_id,
            "MemberCode": self.member_id,
            "Password": self.password
        }
    
    def register_client(self, client_data):
        """
        Register a new client using BSE StAR MF API
        Based on the MF – WEB SERVICES STRUCTURE VERSION 3.5
        """
        if not self.is_authenticated:
            logger.error("Not authenticated - call authenticate() first")
            return None
            
        endpoint = f"{self.base_url}/StarMFCommonAPI/ClientMaster/Registration"
        
        # Build the Param string based on the API structure
        param_string = self._build_client_param_string(client_data)
        
        # Prepare request payload
        payload = {
            "UserId": self.user_id,
            "MemberCode": self.member_id,
            "Password": self.password,
            "RegnType": client_data.get('RegnType', 'NEW'),  # NEW or MOD
            "Param": param_string,
            "Filler1": client_data.get('Filler1', ''),
            "Filler2": client_data.get('Filler2', '')
        }
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        try:
            logger.info(f"Registering client with BSE API...")
            response = requests.post(
                endpoint, 
                json=payload, 
                headers=headers, 
                timeout=30
            )
            
            logger.info(f"BSE API response status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    logger.info(f"Response: {json.dumps(data, indent=2)}")
                    return data
                except json.JSONDecodeError:
                    logger.error(f"Response is not JSON: {response.text[:500]}")
                    return None
            else:
                logger.error(f"API HTTP error: {response.status_code} - {response.text[:500]}")
                return None
                
        except Exception as e:
            logger.error(f"Register client error: {str(e)}")
            return None
    
    def _build_client_param_string(self, data):
        """
        Build the pipe-separated parameter string for client registration
        Based on the BSE API structure with 129 fields
        """
        # Field mapping from the API documentation
        fields = [
            # 1: Client Code (UCC)
            data.get('client_code', ''),
            # 2: Primary Holder First Name
            data.get('first_name', ''),
            # 3: Primary Holder Middle Name
            data.get('middle_name', ''),
            # 4: Primary Holder Last Name
            data.get('last_name', ''),
            # 5: Tax Status (I=Individual, C=Corporate, H=HUF, N=NRI, etc.)
            data.get('tax_status', '01'),
            # 6: Gender (M/F/O)
            data.get('gender', 'M'),
            # 7: Primary Holder DOB (DD/MM/YYYY)
            data.get('dob', ''),
            # 8: Occupation Code
            data.get('occupation_code', '01'),
            # 9: Holding Nature (SI/JO/AS)
            data.get('holding_nature', 'SI'),
            # 10: Second Holder First Name
            data.get('second_holder_fname', ''),
            # 11: Second Holder Middle Name
            data.get('second_holder_mname', ''),
            # 12: Second Holder Last Name
            data.get('second_holder_lname', ''),
            # 13: Third Holder First Name
            data.get('third_holder_fname', ''),
            # 14: Third Holder Middle Name
            data.get('third_holder_mname', ''),
            # 15: Third Holder Last Name
            data.get('third_holder_lname', ''),
            # 16: Second Holder DOB
            data.get('second_holder_dob', ''),
            # 17: Third Holder DOB
            data.get('third_holder_dob', ''),
            # 18: Guardian First Name
            data.get('guardian_fname', ''),
            # 19: Guardian Middle Name
            data.get('guardian_mname', ''),
            # 20: Guardian Last Name
            data.get('guardian_lname', ''),
            # 21: Guardian DOB
            data.get('guardian_dob', ''),
            # 22: Primary Holder PAN Exempt (Y/N)
            data.get('primary_pan_exempt', 'N'),
            # 23: Second Holder PAN Exempt (Y/N)
            data.get('second_pan_exempt', 'N'),
            # 24: Third Holder PAN Exempt (Y/N)
            data.get('third_pan_exempt', 'N'),
            # 25: Guardian PAN Exempt (Y/N)
            data.get('guardian_pan_exempt', 'N'),
            # 26: Primary Holder PAN
            data.get('primary_pan', ''),
            # 27: Second Holder PAN
            data.get('second_pan', ''),
            # 28: Third Holder PAN
            data.get('third_pan', ''),
            # 29: Guardian PAN
            data.get('guardian_pan', ''),
            # 30: Primary Holder Exempt Category
            data.get('primary_exempt_category', ''),
            # 31: Second Holder Exempt Category
            data.get('second_exempt_category', ''),
            # 32: Third Holder Exempt Category
            data.get('third_exempt_category', ''),
            # 33: Guardian Exempt Category
            data.get('guardian_exempt_category', ''),
            # 34: Client Type (P/D - Physical/Demat)
            data.get('client_type', 'P'),
            # 35: PMS Flag (Y/N)
            data.get('pms_flag', 'N'),
            # 36: Default DP (CDSL/NSDL)
            data.get('default_dp', ''),
            # 37: CDSL DPID
            data.get('cdsl_dpid', ''),
            # 38: CDSL CLTID
            data.get('cdsl_cltid', ''),
            # 39: CMBP Id
            data.get('cmbp_id', ''),
            # 40: NSDL DPID
            data.get('nsdl_dpid', ''),
            # 41: NSDL CLTID
            data.get('nsdl_cltid', ''),
            # 42: Account Type 1
            data.get('account_type_1', 'SB'),
            # 43: Account No 1
            data.get('account_no_1', ''),
            # 44: MICR No 1
            data.get('micr_no_1', ''),
            # 45: IFSC Code 1
            data.get('ifsc_code_1', ''),
            # 46: Default Bank Flag 1 (Y/N)
            data.get('default_bank_1', 'Y'),
            # 47: Account Type 2
            data.get('account_type_2', ''),
            # 48: Account No 2
            data.get('account_no_2', ''),
            # 49: MICR No 2
            data.get('micr_no_2', ''),
            # 50: IFSC Code 2
            data.get('ifsc_code_2', ''),
            # 51: Default Bank Flag 2
            data.get('default_bank_2', 'N'),
            # 52: Account Type 3
            data.get('account_type_3', ''),
            # 53: Account No 3
            data.get('account_no_3', ''),
            # 54: MICR No 3
            data.get('micr_no_3', ''),
            # 55: IFSC Code 3
            data.get('ifsc_code_3', ''),
            # 56: Default Bank Flag 3
            data.get('default_bank_3', 'N'),
            # 57: Account Type 4
            data.get('account_type_4', ''),
            # 58: Account No 4
            data.get('account_no_4', ''),
            # 59: MICR No 4
            data.get('micr_no_4', ''),
            # 60: IFSC Code 4
            data.get('ifsc_code_4', ''),
            # 61: Default Bank Flag 4
            data.get('default_bank_4', 'N'),
            # 62: Account Type 5
            data.get('account_type_5', ''),
            # 63: Account No 5
            data.get('account_no_5', ''),
            # 64: MICR No 5
            data.get('micr_no_5', ''),
            # 65: IFSC Code 5
            data.get('ifsc_code_5', ''),
            # 66: Default Bank Flag 5
            data.get('default_bank_5', 'N'),
            # 67: Cheque Name
            data.get('cheque_name', ''),
            # 68: Div Pay Mode (01/02/03/04/05)
            data.get('div_pay_mode', '01'),
            # 69: Address 1
            data.get('address_1', ''),
            # 70: Address 2
            data.get('address_2', ''),
            # 71: Address 3
            data.get('address_3', ''),
            # 72: City
            data.get('city', ''),
            # 73: State
            data.get('state', ''),
            # 74: Pincode
            data.get('pincode', ''),
            # 75: Country
            data.get('country', 'INDIA'),
            # 76: Resi Phone
            data.get('resi_phone', ''),
            # 77: Resi Fax
            data.get('resi_fax', ''),
            # 78: Office Phone
            data.get('office_phone', ''),
            # 79: Office Fax
            data.get('office_fax', ''),
            # 80: Email
            data.get('email', ''),
            # 81: Communication Mode (P/E/M)
            data.get('comm_mode', 'M'),
            # 82: Foreign Address 1
            data.get('foreign_addr_1', ''),
            # 83: Foreign Address 2
            data.get('foreign_addr_2', ''),
            # 84: Foreign Address 3
            data.get('foreign_addr_3', ''),
            # 85: Foreign Address City
            data.get('foreign_city', ''),
            # 86: Foreign Address Pincode
            data.get('foreign_pincode', ''),
            # 87: Foreign Address State
            data.get('foreign_state', ''),
            # 88: Foreign Address Country
            data.get('foreign_country', ''),
            # 89: Foreign Address Resi Phone
            data.get('foreign_resi_phone', ''),
            # 90: Foreign Address Fax
            data.get('foreign_fax', ''),
            # 91: Foreign Address Off Phone
            data.get('foreign_off_phone', ''),
            # 92: Foreign Address Off Fax
            data.get('foreign_off_fax', ''),
            # 93: Indian Mobile No
            data.get('mobile_no', ''),
            # 94: Nominee 1 Name
            data.get('nominee_1_name', ''),
            # 95: Nominee 1 Relationship
            data.get('nominee_1_relation', ''),
            # 96: Nominee 1 Applicable (%)
            data.get('nominee_1_percent', ''),
            # 97: Nominee 1 Minor Flag
            data.get('nominee_1_minor', ''),
            # 98: Nominee 1 DOB
            data.get('nominee_1_dob', ''),
            # 99: Nominee 1 Guardian
            data.get('nominee_1_guardian', ''),
            # 100: Nominee 2 Name
            data.get('nominee_2_name', ''),
            # 101: Nominee 2 Relationship
            data.get('nominee_2_relation', ''),
            # 102: Nominee 2 Applicable (%)
            data.get('nominee_2_percent', ''),
            # 103: Nominee 2 DOB
            data.get('nominee_2_dob', ''),
            # 104: Nominee 2 Minor Flag
            data.get('nominee_2_minor', ''),
            # 105: Nominee 2 Guardian
            data.get('nominee_2_guardian', ''),
            # 106: Nominee 3 Name
            data.get('nominee_3_name', ''),
            # 107: Nominee 3 Relationship
            data.get('nominee_3_relation', ''),
            # 108: Nominee 3 Applicable (%)
            data.get('nominee_3_percent', ''),
            # 109: Nominee 3 DOB
            data.get('nominee_3_dob', ''),
            # 110: Nominee3 Minor Flag
            data.get('nominee_3_minor', ''),
            # 111: Nominee3 Guardian
            data.get('nominee_3_guardian', ''),
            # 112: Primary Holder KYC Type (K/C/B/E)
            data.get('primary_kyc_type', 'K'),
            # 113: Primary Holder CKYC Number
            data.get('primary_ckyc', ''),
            # 114: Second Holder KYC Type
            data.get('second_kyc_type', ''),
            # 115: Second Holder CKYC Number
            data.get('second_ckyc', ''),
            # 116: Third Holder KYC Type
            data.get('third_kyc_type', ''),
            # 117: Third Holder CKYC Number
            data.get('third_ckyc', ''),
            # 118: Guardian KYC Type
            data.get('guardian_kyc_type', ''),
            # 119: Guardian CKYC Number
            data.get('guardian_ckyc', ''),
            # 120: Primary Holder KRA Exempt Ref No
            data.get('primary_kra_exempt', ''),
            # 121: Second Holder KRA Exempt Ref No
            data.get('second_kra_exempt', ''),
            # 122: Third Holder KRA Exempt Ref No
            data.get('third_kra_exempt', ''),
            # 123: Guardian Exempt Ref No
            data.get('guardian_kra_exempt', ''),
            # 124: Aadhaar Updated (Y/N)
            data.get('aadhaar_updated', ''),
            # 125: Mapin Id
            data.get('mapin_id', ''),
            # 126: Paperless Flag (P/Z)
            data.get('paperless_flag', 'P'),
            # 127: LEI No
            data.get('lei_no', ''),
            # 128: LEI Validity
            data.get('lei_validity', ''),
            # 129: Filler 1 (Mobile Declaration Flag)
            data.get('filler_mobile_decl', ''),
        ]
        
        # Join all fields with pipe separator
        return "|".join(fields)
    
    def get_client_details(self, client_code):
        """Get client details from BSE API"""
        if not self.is_authenticated:
            return None
            
        endpoint = f"{self.base_url}/StarMFCommonAPI/ClientMaster/GetClientDetails"
        
        payload = {
            "UserId": self.user_id,
            "MemberCode": self.member_id,
            "Password": self.password,
            "ClientCode": client_code
        }
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        try:
            response = requests.post(
                endpoint, 
                json=payload, 
                headers=headers, 
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Get client details HTTP error: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Get client details error: {str(e)}")
            return None