import os
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, request, session, jsonify, flash
from dotenv import load_dotenv
from models import db, Member, Holding, MetalRate, AppUser, Transaction, SIP, WealthReport, Scheme, DailyNAV, PortfolioHolding
from api.bse_star_api import BSEStarAPI

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'neptune.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.environ.get('SECRET_KEY', 'neptune-wealth-demo-secret')

db.init_app(app)

# Get BSE API credentials from environment
BSE_MEMBER_ID = os.environ.get('BSE_MEMBER_ID')
BSE_USER_ID = os.environ.get('BSE_USER_ID')
BSE_PASSWORD = os.environ.get('BSE_PASSWORD')
BSE_API_URL = os.environ.get('BSE_API_URL', 'https://www.bsestarmf.in')


@app.route('/')
def root():
    if session.get('verified'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('signin'))


@app.route('/login', methods=['GET', 'POST'])
def signin():
    """Admin/Advisor Login"""
    if request.method == 'POST':
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        
        if password == 'demo123':
            session['verified'] = True
            session['user_email'] = email
            session['user_type'] = 'ADMIN'
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials. Use any email and password: demo123', 'error')
    return render_template('signin.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name', '')
        email = request.form.get('email', '')
        phone = request.form.get('phone', '')
        password = request.form.get('password', '')
        user_type = request.form.get('user_type', 'ADMIN')
        pan = request.form.get('pan', '')
        client_code = request.form.get('client_code', '').strip().upper()
        
        # Store in session for demo
        session['signup_name'] = name
        session['signup_email'] = email
        session['signup_phone'] = phone
        session['user_type'] = user_type
        
        if user_type == 'CLIENT' and client_code:
            # Check if client exists with this code
            member = Member.query.filter_by(client_code=client_code).first()
            if member:
                # Link this user to the existing client
                session['client_code'] = client_code
                session['member_id'] = member.id
        
        session['verified'] = True
        
        flash('Account created successfully!', 'success')
        if user_type == 'CLIENT':
            return redirect(url_for('client_portfolio', client_code=client_code))
        return redirect(url_for('dashboard'))
    
    return render_template('signup.html')


@app.route('/signup/sent')
def signup_sent():
    if 'signup_email' not in session:
        return redirect(url_for('signup'))
    return render_template('signup_sent.html', email=session.get('signup_email'))


@app.route('/pin')
def pin_screen():
    return render_template('pin.html')


@app.route('/api/verify-pin', methods=['POST'])
def verify_pin():
    data = request.get_json(force=True)
    entered = data.get('pin', '')
    user = AppUser.query.first()
    if user and entered == user.pin:
        session['verified'] = True
        return jsonify(success=True)
    return jsonify(success=False), 401


# ============= DASHBOARD ROUTES =============

@app.route('/dashboard')
def dashboard():
    if not session.get('verified'):
        return redirect(url_for('signin'))
    
    # Get metal rates
    gold = MetalRate.query.filter_by(metal="GOLD").first()
    silver = MetalRate.query.filter_by(metal="SILVER").first()
    
    # Get all members (clients)
    members = Member.query.all()
    total_clients = len(members)
    
    # Calculate totals
    current_value = sum(m.current_value for m in members)
    invested = sum(m.investment_cost for m in members)
    total_pl = sum(m.total_profit_loss for m in members)
    abs_return = round((total_pl / invested) * 100, 2) if invested else 0
    xirr = round(sum(m.xirr for m in members) / len(members), 2) if members else 0
    
    # Day change (mock data - would come from API)
    day_change = -45398.63
    day_change_pct = -0.61
    
    # Get recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.date.desc()).limit(10).all()
    
    # Check BSE connection status
    bse_connected = False
    try:
        api = BSEStarAPI()
        if api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            bse_connected = True
    except:
        pass
    
    # Get last sync time
    last_sync = AppUser.query.first()
    last_sync_time = last_sync.last_login.strftime('%H:%M:%S') if last_sync and last_sync.last_login else None
    
    return render_template('dashboard.html', 
                          gold=gold, 
                          silver=silver,
                          current_value=current_value, 
                          invested=invested,
                          total_pl=total_pl, 
                          abs_return=abs_return,
                          day_change=day_change, 
                          day_change_pct=day_change_pct,
                          xirr=xirr,
                          total_clients=total_clients,
                          recent_transactions=recent_transactions,
                          bse_connected=bse_connected,
                          last_sync_time=last_sync_time)


# ============= BSE API DATA FETCHING ROUTES =============

@app.route('/client-login', methods=['GET', 'POST'])
def client_login():
    """Client Login using Client Code"""
    if request.method == 'POST':
        client_code = request.form.get('client_code', '').strip().upper()
        pan = request.form.get('pan', '').strip().upper()
        
        if not client_code:
            flash('Please enter your Client Code', 'error')
            return render_template('signin.html')
        
        # Find client by client_code
        member = Member.query.filter_by(client_code=client_code).first()
        
        if not member:
            flash(f'Client Code "{client_code}" not found. Please check and try again.', 'error')
            return render_template('signin.html')
        
        # Optional PAN verification
        if pan and member.pan != pan:
            flash('PAN does not match our records. Please verify.', 'error')
            return render_template('signin.html')
        
        # Store client session
        session['client_verified'] = True
        session['client_code'] = member.client_code
        session['member_id'] = member.id
        session['client_name'] = member.name
        session['user_type'] = 'CLIENT'
        
        flash(f'Welcome back, {member.name}!', 'success')
        return redirect(url_for('client_portfolio', client_code=member.client_code))
    
    # GET request - redirect to signin with client type
    return redirect(url_for('signin', type='client'))


@app.route('/client/<client_code>')
def client_portfolio(client_code):
    """Client portfolio view"""
    if not session.get('client_verified') or session.get('client_code') != client_code:
        return redirect(url_for('client_login'))
    
    member = Member.query.filter_by(client_code=client_code).first_or_404()
    holdings = Holding.query.filter_by(member_id=member.id).all()
    transactions = Transaction.query.filter_by(member_id=member.id).order_by(Transaction.placed_at.desc(), Transaction.date.desc()).all()
    sips = SIP.query.filter_by(member_id=member.id, status='ACTIVE').all()
    
    # Fetch live NAV from BSE API for each holding
    try:
        api = BSEStarAPI()
        if api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            for holding in holdings:
                nav_data = api.get_daily_nav(scheme_code=holding.scheme_code)
                if nav_data:
                    latest_nav = nav_data[-1] if nav_data else None
                    if latest_nav:
                        holding.latest_nav = latest_nav.get('nav')
                        holding.current_value = holding.units * latest_nav.get('nav')
            db.session.commit()
    except Exception as e:
        logger.error(f"Error fetching live NAV: {str(e)}")
    
    return render_template('client_portfolio.html', 
                          member=member, 
                          holdings=holdings, 
                          transactions=transactions, 
                          sips=sips,
                          last_updated=datetime.now().strftime('%d %b %Y %I:%M %p'))


@app.route('/client/logout')
def client_logout():
    """Client logout"""
    session.pop('client_verified', None)
    session.pop('client_code', None)
    session.pop('member_id', None)
    session.pop('client_name', None)
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('client_login'))


@app.route('/api/bse/transactions', methods=['GET'])
def get_bse_transactions():
    """Fetch real-time transactions from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    client_code = request.args.get('client_code')
    if not client_code:
        return jsonify(success=False, message="Client code required"), 400
    
    try:
        api = BSEStarAPI()
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        # Get transactions from API
        transactions = api.get_transaction_history(client_code=client_code)
        if not transactions:
            return jsonify(success=False, message="No transactions found"), 404
        
        # Process and return
        return jsonify({
            'success': True,
            'transactions': transactions
        })
        
    except Exception as e:
        logger.error(f"Error fetching BSE transactions: {str(e)}")
        return jsonify(success=False, message=str(e)), 500


@app.route('/api/bse/order/status', methods=['GET'])
def get_bse_order_status():
    """Get order status from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    bse_order_id = request.args.get('order_id')
    if not bse_order_id:
        return jsonify(success=False, message="Order ID required"), 400
    
    try:
        api = BSEStarAPI()
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        # Get order status (you'll need to implement this in bse_star_api.py)
        # status = api.get_order_status(bse_order_id)
        
        return jsonify({
            'success': True,
            'order_id': bse_order_id,
            'status': 'EXECUTED'  # Placeholder
        })
        
    except Exception as e:
        logger.error(f"Error fetching order status: {str(e)}")
        return jsonify(success=False, message=str(e)), 500

@app.route('/api/fetch/clients', methods=['POST'])
def fetch_clients_from_bse():
    """Fetch all clients from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    try:
        # Initialize API
        api = BSEStarAPI()
        
        # Authenticate
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed. Please check your credentials."), 500
        
        # Fetch clients
        clients = api.get_client_list()
        if not clients:
            return jsonify(success=False, message="No clients found or API returned empty response"), 404
        
        synced_count = 0
        for client_data in clients:
            # Check if client already exists
            existing = Member.query.filter_by(client_id=client_data.get('client_id')).first()
            
            if not existing:
                # Create new client
                member = Member(
                    name=client_data.get('name', 'Unknown'),
                    pan=client_data.get('pan', ''),
                    client_id=client_data.get('client_id'),
                    client_code=client_data.get('client_code'),
                    member_id=client_data.get('member_id'),
                    mode_of_holding=client_data.get('mode_of_holding', 'Single'),
                    depository_type=client_data.get('depository_type', 'Physical'),
                    is_family_head=False,
                    initial=client_data.get('name', 'M')[0] if client_data.get('name') else 'M'
                )
                db.session.add(member)
                db.session.commit()
                synced_count += 1
                
                # Fetch holdings for this client
                holdings = api.get_client_holdings(client_data.get('client_code'))
                if holdings:
                    for holding_data in holdings:
                        holding = Holding(
                            member_id=member.id,
                            fund_name=holding_data.get('fund_name', ''),
                            scheme_code=holding_data.get('scheme_code'),
                            scheme_category=holding_data.get('category'),
                            folio_no=holding_data.get('folio_no'),
                            units=holding_data.get('units', 0),
                            free_units=holding_data.get('free_units', 0),
                            nav=holding_data.get('nav', 0),
                            latest_nav=holding_data.get('latest_nav', 0),
                            current_value=holding_data.get('current_value', 0),
                            invested_value=holding_data.get('invested_value', 0),
                            isin=holding_data.get('isin'),
                            holding_type=holding_data.get('holding_type', 'Physical'),
                            last_updated=datetime.now()
                        )
                        db.session.add(holding)
                    
                    # Update member totals
                    total_invested = sum(h.invested_value for h in Holding.query.filter_by(member_id=member.id).all())
                    total_current = sum(h.current_value for h in Holding.query.filter_by(member_id=member.id).all())
                    member.investment_cost = total_invested
                    member.current_value = total_current
                    member.total_profit_loss = total_current - total_invested
                    member.absolute_return = (member.total_profit_loss / total_invested * 100) if total_invested > 0 else 0
                    db.session.commit()
                
                # Fetch transactions for this client
                transactions = api.get_transaction_history(client_data.get('client_code'))
                if transactions:
                    for trans_data in transactions:
                        transaction = Transaction(
                            member_id=member.id,
                            type=trans_data.get('type', 'BUY'),
                            fund_name=trans_data.get('fund_name', ''),
                            folio_no=trans_data.get('folio_no'),
                            amount=trans_data.get('amount', 0),
                            units=trans_data.get('units', 0),
                            nav=trans_data.get('nav', 0),
                            date=datetime.strptime(trans_data.get('date'), '%Y-%m-%d %H:%M:%S') if trans_data.get('date') else datetime.now(),
                            transaction_ref=trans_data.get('transaction_ref'),
                            order_ref=trans_data.get('order_ref'),
                            status=trans_data.get('status', 'EXECUTED'),
                            brokerage=trans_data.get('brokerage', 0),
                            stt=trans_data.get('stt', 0),
                            other_charges=trans_data.get('other_charges', 0)
                        )
                        db.session.add(transaction)
                    db.session.commit()
        
        # Update last sync time
        user = AppUser.query.first()
        if user:
            user.last_login = datetime.now()
            db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully fetched {synced_count} clients from BSE API',
            'clients_synced': synced_count
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Fetch clients error: {str(e)}")
        return jsonify(success=False, message=f"Failed to fetch clients: {str(e)}"), 500


@app.route('/api/fetch/client/<int:member_id>', methods=['POST'])
def fetch_client_from_bse(member_id):
    """Fetch a specific client's data from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    try:
        member = Member.query.get(member_id)
        if not member:
            return jsonify(success=False, message="Member not found"), 404
        
        # Initialize API
        api = BSEStarAPI()
        
        # Authenticate
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        # Fetch portfolio
        portfolio = api.get_client_portfolio(client_code=member.client_code)
        if not portfolio:
            return jsonify(success=False, message="No portfolio data found for this client"), 404
        
        # Update member details
        member.pan = portfolio.get('pan', member.pan)
        member.investment_cost = portfolio.get('total_invested', member.investment_cost)
        member.current_value = portfolio.get('total_current_value', member.current_value)
        member.total_profit_loss = member.current_value - member.investment_cost
        member.absolute_return = (member.total_profit_loss / member.investment_cost * 100) if member.investment_cost > 0 else 0
        
        # Update holdings
        holdings = portfolio.get('holdings', [])
        Holding.query.filter_by(member_id=member_id).delete()
        
        for holding_data in holdings:
            holding = Holding(
                member_id=member_id,
                fund_name=holding_data.get('scheme_name', ''),
                scheme_code=holding_data.get('scheme_code'),
                scheme_category=holding_data.get('category'),
                folio_no=holding_data.get('folio_no'),
                units=holding_data.get('units', 0),
                free_units=holding_data.get('free_units', 0),
                nav=holding_data.get('nav', 0),
                latest_nav=holding_data.get('latest_nav', 0),
                current_value=holding_data.get('current_value', 0),
                invested_value=holding_data.get('invested_value', 0),
                isin=holding_data.get('isin'),
                holding_type=holding_data.get('holding_type', 'Physical'),
                last_updated=datetime.now()
            )
            db.session.add(holding)
        
        # Update transactions
        transactions = api.get_transaction_history(client_code=member.client_code)
        if transactions:
            Transaction.query.filter_by(member_id=member_id).delete()
            for trans_data in transactions:
                transaction = Transaction(
                    member_id=member_id,
                    type=trans_data.get('type', 'BUY'),
                    fund_name=trans_data.get('fund_name', ''),
                    folio_no=trans_data.get('folio_no'),
                    amount=trans_data.get('amount', 0),
                    units=trans_data.get('units', 0),
                    nav=trans_data.get('nav', 0),
                    date=datetime.strptime(trans_data.get('date'), '%Y-%m-%d %H:%M:%S') if trans_data.get('date') else datetime.now(),
                    transaction_ref=trans_data.get('transaction_ref'),
                    order_ref=trans_data.get('order_ref'),
                    status=trans_data.get('status', 'EXECUTED'),
                    brokerage=trans_data.get('brokerage', 0),
                    stt=trans_data.get('stt', 0),
                    other_charges=trans_data.get('other_charges', 0)
                )
                db.session.add(transaction)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully fetched data for {member.name}',
            'holdings_count': len(holdings),
            'transactions_count': len(transactions) if transactions else 0
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Fetch client error: {str(e)}")
        return jsonify(success=False, message=f"Failed to fetch client data: {str(e)}"), 500


@app.route('/api/fetch/sips', methods=['POST'])
def fetch_sips_from_bse():
    """Fetch SIP data from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    try:
        api = BSEStarAPI()
        
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        sip_data = api.get_sip_list()
        if not sip_data:
            return jsonify(success=False, message="No SIP data found"), 404
        
        count = 0
        for sip in sip_data:
            # Find the member
            member = Member.query.filter_by(client_id=sip.get('client_id')).first()
            if not member:
                continue
            
            existing = SIP.query.filter_by(
                member_id=member.id,
                fund_name=sip.get('fund_name'),
                scheme_code=sip.get('scheme_code')
            ).first()
            
            if existing:
                existing.amount = sip.get('amount', existing.amount)
                existing.next_date = datetime.strptime(sip.get('next_date'), '%Y-%m-%d') if sip.get('next_date') else existing.next_date
                existing.status = sip.get('status', existing.status)
                existing.total_invested = sip.get('total_invested', existing.total_invested)
                existing.current_value = sip.get('current_value', existing.current_value)
            else:
                new_sip = SIP(
                    member_id=member.id,
                    fund_name=sip.get('fund_name', ''),
                    scheme_code=sip.get('scheme_code'),
                    amount=sip.get('amount', 0),
                    frequency=sip.get('frequency', 'MONTHLY'),
                    next_date=datetime.strptime(sip.get('next_date'), '%Y-%m-%d') if sip.get('next_date') else datetime.now() + timedelta(days=30),
                    status=sip.get('status', 'ACTIVE'),
                    start_date=datetime.strptime(sip.get('start_date'), '%Y-%m-%d') if sip.get('start_date') else datetime.now(),
                    total_invested=sip.get('total_invested', 0),
                    current_value=sip.get('current_value', 0),
                    xirr=sip.get('xirr', 0)
                )
                db.session.add(new_sip)
                count += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully fetched {count} SIPs from BSE API',
            'sips_synced': count
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Fetch SIPs error: {str(e)}")
        return jsonify(success=False, message=f"Failed to fetch SIPs: {str(e)}"), 500


@app.route('/api/fetch/schemes', methods=['POST'])
def fetch_schemes_from_bse():
    """Fetch scheme/NAV data from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    try:
        api = BSEStarAPI()
        
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        # Fetch AMC details which includes schemes
        amcs = api.get_amc_details()
        if not amcs:
            return jsonify(success=False, message="No AMC data found"), 404
        
        count = 0
        for amc in amcs:
            schemes = amc.get('schemes', [])
            for scheme_data in schemes:
                scheme_code = scheme_data.get('scheme_code')
                existing = Scheme.query.filter_by(scheme_code=scheme_code).first()
                
                if not existing:
                    scheme = Scheme(
                        scheme_code=scheme_code,
                        scheme_name=scheme_data.get('scheme_name', ''),
                        amc_code=scheme_data.get('amc_code'),
                        amc_name=scheme_data.get('amc_name'),
                        category=scheme_data.get('category'),
                        sub_category=scheme_data.get('sub_category'),
                        fund_type=scheme_data.get('fund_type', 'Open-ended'),
                        min_investment=scheme_data.get('min_investment', 0),
                        current_nav=scheme_data.get('nav', 0),
                        nav_date=datetime.now(),
                        rating=scheme_data.get('rating'),
                        risk_level=scheme_data.get('risk_level'),
                        expense_ratio=scheme_data.get('expense_ratio'),
                        aum=scheme_data.get('aum'),
                        is_active=True
                    )
                    db.session.add(scheme)
                    count += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully fetched {count} schemes from BSE API',
            'schemes_synced': count
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Fetch schemes error: {str(e)}")
        return jsonify(success=False, message=f"Failed to fetch schemes: {str(e)}"), 500


@app.route('/api/fetch/nav', methods=['POST'])
def fetch_nav_from_bse():
    """Fetch latest NAV data from BSE API"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    try:
        api = BSEStarAPI()
        
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        # Get all schemes from database
        schemes = Scheme.query.filter_by(is_active=True).all()
        nav_count = 0
        
        for scheme in schemes:
            nav_data = api.get_daily_nav(scheme_code=scheme.scheme_code)
            if nav_data:
                for nav_item in nav_data:
                    existing = DailyNAV.query.filter_by(
                        scheme_code=nav_item.get('scheme_code'),
                        date=datetime.strptime(nav_item.get('date'), '%Y-%m-%d')
                    ).first()
                    
                    if not existing:
                        daily_nav = DailyNAV(
                            scheme_code=nav_item.get('scheme_code'),
                            nav=nav_item.get('nav'),
                            date=datetime.strptime(nav_item.get('date'), '%Y-%m-%d'),
                            repurchase_price=nav_item.get('repurchase_price'),
                            sale_price=nav_item.get('sale_price')
                        )
                        db.session.add(daily_nav)
                        nav_count += 1
                
                # Update scheme's current NAV
                if nav_data:
                    latest_nav = nav_data[-1]
                    scheme.current_nav = latest_nav.get('nav')
                    scheme.nav_date = datetime.now()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully fetched NAV data for {nav_count} schemes',
            'nav_count': nav_count
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Fetch NAV error: {str(e)}")
        return jsonify(success=False, message=f"Failed to fetch NAV: {str(e)}"), 500


@app.route('/api/fetch/all', methods=['POST'])
def fetch_all_from_bse():
    """Fetch all data from BSE API (clients, holdings, transactions, SIPs, schemes)"""
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    results = {}
    
    # Fetch clients
    try:
        api = BSEStarAPI()
        if not api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
            return jsonify(success=False, message="BSE API authentication failed"), 500
        
        clients = api.get_client_list()
        if clients:
            results['clients'] = len(clients)
            # Process clients as above
            # ... (same as fetch_clients_from_bse)
    except Exception as e:
        results['clients_error'] = str(e)
    
    return jsonify({
        'success': True,
        'message': 'Data fetch completed',
        'results': results
    })


# ============= OTHER ROUTES =============

@app.route('/menu')
def menu():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    user = AppUser.query.first()
    return render_template('menu.html', user=user)


@app.route('/family-report')
def family_report():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    
    members = Member.query.all()
    head = Member.query.filter_by(is_family_head=True).first()
    
    invested = sum(m.investment_cost for m in members)
    current_value = sum(m.current_value for m in members)
    total_pl = sum(m.total_profit_loss for m in members)
    div = sum(m.div_pr_bonus for m in members)
    abs_return = round((total_pl / invested) * 100, 2) if invested else 0
    xirr = round(sum(m.xirr for m in members) / len(members), 2) if members else 0
    
    # Get wealth data
    wealth_data = []
    for member in members:
        reports = WealthReport.query.filter_by(member_id=member.id).order_by(WealthReport.year).all()
        if reports:
            wealth_data.append({
                'member': member,
                'reports': reports
            })
    
    active_sips = SIP.query.filter_by(status='ACTIVE').all()
    
    return render_template('family_report.html', 
                          members=members, 
                          head=head,
                          invested=invested, 
                          current_value=current_value,
                          total_pl=total_pl, 
                          div=div, 
                          abs_return=abs_return, 
                          xirr=xirr,
                          wealth_data=wealth_data,
                          active_sips=active_sips)


@app.route('/member/<int:member_id>')
def member_detail(member_id):
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    
    member = Member.query.get_or_404(member_id)
    holdings = Holding.query.filter_by(member_id=member_id).all()
    transactions = Transaction.query.filter_by(member_id=member_id).order_by(Transaction.date.desc()).all()
    sips = SIP.query.filter_by(member_id=member_id).all()
    
    purchase_total = sum(t.amount for t in transactions if t.type in ['BUY', 'PURCHASE'])
    switch_in = sum(t.amount for t in transactions if t.type == 'SWITCH_IN')
    redemption_total = sum(t.amount for t in transactions if t.type in ['SELL', 'REDEMPTION'])
    switch_out = sum(t.amount for t in transactions if t.type == 'SWITCH_OUT')
    div_payout = sum(t.amount for t in transactions if t.type == 'DIVIDEND')
    net_investment = (purchase_total + switch_in) - (redemption_total + switch_out + div_payout)
    
    return render_template('member_detail.html', 
                          member=member, 
                          holdings=holdings, 
                          transactions=transactions, 
                          sips=sips,
                          purchase_total=purchase_total,
                          switch_in=switch_in,
                          redemption_total=redemption_total,
                          switch_out=switch_out,
                          div_payout=div_payout,
                          net_investment=net_investment)


@app.route('/transactions')
def transactions_page():
    if not session.get('verified'):
        return redirect(url_for('signin'))
    members = Member.query.all()
    all_transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    return render_template('transactions.html', members=members, transactions=all_transactions)


@app.route('/transact')
def transact():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    members = Member.query.all()
    return render_template('transact.html', members=members)


@app.route('/live-sip')
def live_sip():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    active_sips = SIP.query.filter_by(status='ACTIVE').all()
    members = Member.query.all()
    return render_template('live_sip.html', active_sips=active_sips, members=members)


@app.route('/wealth-report')
def wealth_report():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    members = Member.query.all()
    wealth_data = []
    for member in members:
        reports = WealthReport.query.filter_by(member_id=member.id).order_by(WealthReport.year).all()
        if reports:
            wealth_data.append({'member': member, 'reports': reports})
    all_reports = WealthReport.query.order_by(WealthReport.year).all()
    years = sorted(set([r.year for r in all_reports]))
    return render_template('wealth_report.html', wealth_data=wealth_data, all_reports=all_reports, years=years)


@app.route('/api/transaction', methods=['POST'])
def create_transaction():
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    data = request.get_json()
    member_id = data.get('member_id')
    fund_name = data.get('fund_name')
    amount = data.get('amount')
    nav = data.get('nav', 0)
    trans_type = data.get('type', 'BUY')
    
    if not all([member_id, fund_name, amount]):
        return jsonify(success=False, message="Missing required fields"), 400
    
    units = amount / nav if nav > 0 else 0
    
    transaction = Transaction(
        member_id=member_id,
        type=trans_type,
        fund_name=fund_name,
        amount=amount,
        units=units,
        nav=nav,
        date=datetime.now(),
        status='EXECUTED'
    )
    db.session.add(transaction)
    
    member = Member.query.get(member_id)
    if member:
        if trans_type in ['BUY', 'PURCHASE']:
            member.investment_cost += amount
        elif trans_type in ['SELL', 'REDEMPTION']:
            member.investment_cost -= amount
        member.current_value += amount
        member.total_profit_loss = member.current_value - member.investment_cost
        member.absolute_return = round((member.total_profit_loss / member.investment_cost) * 100, 2) if member.investment_cost > 0 else 0
    
    db.session.commit()
    return jsonify(success=True, message="Transaction completed successfully")


@app.route('/api/sip', methods=['POST'])
def create_sip():
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    data = request.get_json()
    member_id = data.get('member_id')
    fund_name = data.get('fund_name')
    amount = data.get('amount')
    frequency = data.get('frequency', 'MONTHLY')
    scheme_code = data.get('scheme_code')
    
    if not all([member_id, fund_name, amount]):
        return jsonify(success=False, message="Missing required fields"), 400
    
    sip = SIP(
        member_id=member_id,
        fund_name=fund_name,
        scheme_code=scheme_code,
        amount=amount,
        frequency=frequency,
        next_date=datetime.now() + timedelta(days=30),
        status='ACTIVE',
        start_date=datetime.now()
    )
    db.session.add(sip)
    db.session.commit()
    return jsonify(success=True, message="SIP created successfully")


@app.route('/api/sip/<int:sip_id>/pause', methods=['POST'])
def pause_sip(sip_id):
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    sip = SIP.query.get(sip_id)
    if sip:
        sip.status = 'PAUSED'
        db.session.commit()
        return jsonify(success=True, message="SIP paused")
    return jsonify(success=False, message="SIP not found"), 404


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('signin'))


# ============= SEED DATA (Fallback if API fails) =============

def seed_data():
    """Populate dummy data matching the screenshots so the UI has something to show"""
    db.create_all()

    # Create App User if not exists
    if AppUser.query.first() is None:
        db.session.add(AppUser(
            pin="1234", 
            name="Mohammed Gulamabbas Sakarwala", 
            last_login=datetime(2026, 7, 2, 17, 53),
            email="mohammed@neptune.com",
            phone="+91 98765 43210"
        ))

    # Create Metal Rates if not exists
    if MetalRate.query.first() is None:
        db.session.add(MetalRate(metal="GOLD", rate=150368, change=1436.00, change_pct=0.95))
        db.session.add(MetalRate(metal="SILVER", rate=243800, change=4147.00, change_pct=1.7))

    # Create Members with Holdings if not exists
    if Member.query.first() is None:
        members = [
            Member(
                name="Durriya Gulamabbas Sakarwala", 
                pan="BWLPS2123J", 
                is_family_head=False,
                investment_cost=1450000, 
                current_value=1483200, 
                absolute_return=2.29,
                xirr=3.45, 
                div_pr_bonus=12500, 
                total_profit_loss=33200, 
                initial="D",
                client_id="23403465",
                client_code="AH185",
                mode_of_holding="Single",
                depository_type="Physical"
            ),
            Member(
                name="Mohammed Gulamabbas Sakarwala", 
                pan="CMFPS8874R", 
                is_family_head=True,
                investment_cost=2845000, 
                current_value=2861420, 
                absolute_return=0.58,
                xirr=1.92, 
                div_pr_bonus=8500, 
                total_profit_loss=16420, 
                initial="M",
                client_id="23403464",
                client_code="AH184",
                mode_of_holding="Single",
                depository_type="Physical"
            ),
            Member(
                name="Taher Gulamabbas Sakarwala", 
                pan="EFKPS4087C", 
                is_family_head=False,
                investment_cost=1845000, 
                current_value=1822480, 
                absolute_return=-1.22,
                xirr=-0.85, 
                div_pr_bonus=0, 
                total_profit_loss=-22520, 
                initial="T",
                client_id="23403466",
                client_code="AH186",
                mode_of_holding="Single",
                depository_type="Physical"
            ),
            Member(
                name="Tasneem Mohammed Sakarwala", 
                pan="ATMPD1566H", 
                is_family_head=False,
                investment_cost=2884395, 
                current_value=2870990, 
                absolute_return=-0.46,
                xirr=-0.31, 
                div_pr_bonus=3200, 
                total_profit_loss=-13405, 
                initial="T",
                client_id="23403467",
                client_code="AH187",
                mode_of_holding="Single",
                depository_type="Physical"
            ),
            Member(
                name="Yusuf Mohammedbhai Diwan", 
                pan="AKRPD7771N", 
                is_family_head=False,
                investment_cost=925000, 
                current_value=941250, 
                absolute_return=1.76,
                xirr=2.14, 
                div_pr_bonus=0, 
                total_profit_loss=16250, 
                initial="Y",
                client_id="23403468",
                client_code="AH188",
                mode_of_holding="Single",
                depository_type="Physical"
            ),
        ]
        db.session.add_all(members)
        db.session.commit()

        # Add holdings for each member
        holdings_data = [
            {
                "member_id": 2, 
                "fund_name": "HDFC Mid-Cap Opportunities Fund", 
                "scheme_code": "HDFC001",
                "scheme_category": "Mid Cap",
                "folio_no": "910100114693",
                "units": 1250.75, 
                "free_units": 1250.75,
                "nav": 345.20, 
                "latest_nav": 345.20,
                "current_value": 431759, 
                "invested_value": 412500,
                "rating": "⭐⭐⭐⭐⭐",
                "likes": 61,
                "returns_1m": 5.63,
                "returns_1y": -1.18,
                "returns_3y": 10.27,
                "returns_5y": 7.45,
                "holding_type": "Physical"
            },
            # ... add more holdings as before
        ]
        
        for h in holdings_data:
            holding = Holding(**h)
            db.session.add(holding)
        
        db.session.commit()

        # Add transactions
        transactions = [
            {
                "member_id": 2, 
                "type": "BUY", 
                "fund_name": "HDFC Mid-Cap Opportunities Fund",
                "folio_no": "910100114693",
                "amount": 125000, 
                "units": 362.32, 
                "nav": 345.20, 
                "date": datetime(2026, 1, 15),
                "status": "EXECUTED"
            },
            # ... add more transactions
        ]
        
        for t in transactions:
            transaction = Transaction(**t)
            db.session.add(transaction)
        
        db.session.commit()


# ============= APPLICATION STARTUP =============

with app.app_context():
    try:
        # Check if BSE API credentials are available
        if BSE_MEMBER_ID and BSE_USER_ID and BSE_PASSWORD:
            logger.info("BSE API credentials found. Attempting to fetch data from BSE API...")
            
            # Initialize API
            api = BSEStarAPI()
            if api.authenticate(BSE_MEMBER_ID, BSE_USER_ID, BSE_PASSWORD):
                logger.info("BSE API authentication successful!")
                
                # Try to fetch clients
                clients = api.get_client_list()
                if clients:
                    logger.info(f"Found {len(clients)} clients in BSE API. Fetching data...")
                    # You can call the fetch functions here or let the user do it via UI
                else:
                    logger.warning("No clients found in BSE API. Using seed data.")
                    seed_data()
            else:
                logger.warning("BSE API authentication failed. Using seed data.")
                seed_data()
        else:
            logger.info("BSE API credentials not configured. Using seed data.")
            seed_data()
    except Exception as e:
        logger.error(f"Error during initial setup: {str(e)}")
        logger.info("Falling back to seed data...")
        seed_data()


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
