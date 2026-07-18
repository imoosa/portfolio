from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy.orm import relationship

db = SQLAlchemy()

class AppUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pin = db.Column(db.String(4), nullable=False, default="1234")
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    last_login = db.Column(db.DateTime)
    user_type = db.Column(db.String(20), default="ADMIN")  # ADMIN, CLIENT
    
    # For admin users
    member_id = db.Column(db.String(50))
    bse_user_id = db.Column(db.String(50))
    bse_password = db.Column(db.String(100))
    
    # For client users
    client_code = db.Column(db.String(20))
    member_id_ref = db.Column(db.Integer, db.ForeignKey('member.id'))
    member = relationship('Member', backref='app_users')

class MetalRate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    metal = db.Column(db.String(10), nullable=False)
    rate = db.Column(db.Float, nullable=False)
    change = db.Column(db.Float, nullable=False)
    change_pct = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default="INR")
    last_updated = db.Column(db.DateTime, default=datetime.now)

class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    pan = db.Column(db.String(20), nullable=False)
    client_code = db.Column(db.String(20), unique=True, nullable=False)  # e.g., MZ001
    is_family_head = db.Column(db.Boolean, default=False)
    initial = db.Column(db.String(1), default="M")
    investment_cost = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    absolute_return = db.Column(db.Float, default=0)
    xirr = db.Column(db.Float, default=0)
    div_pr_bonus = db.Column(db.Float, default=0)
    total_profit_loss = db.Column(db.Float, default=0)
    
    # BSE API fields
    client_id = db.Column(db.String(20))
    member_id = db.Column(db.String(20))
    mode_of_holding = db.Column(db.String(20), default="Single")
    depository_type = db.Column(db.String(20), default="Physical")
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    
    # Family tree
    parent_member_id = db.Column(db.Integer, db.ForeignKey('member.id'))
    children = relationship('Member', backref=db.backref('parent', remote_side=[id]))

    holdings = relationship('Holding', backref='member', lazy=True)
    transactions = relationship('Transaction', backref='member', lazy=True)
    sips = relationship('SIP', backref='member', lazy=True)
    wealth_reports = relationship('WealthReport', backref='member', lazy=True)

class Holding(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    fund_name = db.Column(db.String(200), nullable=False)
    scheme_code = db.Column(db.String(50))
    scheme_category = db.Column(db.String(50))
    folio_no = db.Column(db.String(50))
    units = db.Column(db.Float, default=0)
    free_units = db.Column(db.Float, default=0)
    nav = db.Column(db.Float, default=0)
    latest_nav = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    invested_value = db.Column(db.Float, default=0)
    purchase_date = db.Column(db.DateTime)
    purchase_nav = db.Column(db.Float)
    holding_type = db.Column(db.String(20), default="Physical")
    isin = db.Column(db.String(20))
    rating = db.Column(db.String(10))
    likes = db.Column(db.Integer, default=0)
    returns_1m = db.Column(db.Float)
    returns_1y = db.Column(db.Float)
    returns_3y = db.Column(db.Float)
    returns_5y = db.Column(db.Float)
    last_updated = db.Column(db.DateTime, default=datetime.now)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    fund_name = db.Column(db.String(200), nullable=False)
    folio_no = db.Column(db.String(50))
    amount = db.Column(db.Float, nullable=False)
    units = db.Column(db.Float, default=0)
    nav = db.Column(db.Float, default=0)
    date = db.Column(db.DateTime, default=datetime.now)
    placed_at = db.Column(db.DateTime)  # BSE order placed time
    bse_order_id = db.Column(db.String(50))
    transaction_ref = db.Column(db.String(50))
    order_ref = db.Column(db.String(50))
    status = db.Column(db.String(20), default='EXECUTED')
    brokerage = db.Column(db.Float, default=0)
    stt = db.Column(db.Float, default=0)
    other_charges = db.Column(db.Float, default=0)
    remarks = db.Column(db.String(200))

class SIP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    fund_name = db.Column(db.String(200), nullable=False)
    scheme_code = db.Column(db.String(50))
    amount = db.Column(db.Float, nullable=False)
    frequency = db.Column(db.String(20), default='MONTHLY')
    next_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='ACTIVE')
    start_date = db.Column(db.DateTime, default=datetime.now)
    end_date = db.Column(db.DateTime)
    total_invested = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    xirr = db.Column(db.Float, default=0)

class WealthReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    total_assets = db.Column(db.Float, default=0)
    investments = db.Column(db.Float, default=0)
    savings = db.Column(db.Float, default=0)
    purchase_total = db.Column(db.Float, default=0)
    switch_in = db.Column(db.Float, default=0)
    redemption = db.Column(db.Float, default=0)
    switch_out = db.Column(db.Float, default=0)
    div_payout = db.Column(db.Float, default=0)
    net_investment = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)

class Scheme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    scheme_code = db.Column(db.String(50), unique=True, nullable=False)
    scheme_name = db.Column(db.String(200), nullable=False)
    amc_code = db.Column(db.String(20))
    amc_name = db.Column(db.String(100))
    category = db.Column(db.String(50))
    sub_category = db.Column(db.String(50))
    fund_type = db.Column(db.String(20), default="Open-ended")
    min_investment = db.Column(db.Float)
    launch_date = db.Column(db.DateTime)
    current_nav = db.Column(db.Float)
    nav_date = db.Column(db.DateTime)
    rating = db.Column(db.String(10))
    likes = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    risk_level = db.Column(db.String(20))
    expense_ratio = db.Column(db.Float)
    aum = db.Column(db.Float)

class DailyNAV(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    scheme_code = db.Column(db.String(50), db.ForeignKey('scheme.scheme_code'))
    nav = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, nullable=False)
    repurchase_price = db.Column(db.Float)
    sale_price = db.Column(db.Float)
    net_assets = db.Column(db.Float)

class PortfolioHolding(db.Model):
    """Real-time Portfolio Holdings from BSE API"""
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'))
    scheme_code = db.Column(db.String(50), db.ForeignKey('scheme.scheme_code'))
    folio_number = db.Column(db.String(50))
    units = db.Column(db.Float, default=0)
    nav = db.Column(db.Float, default=0)
    invested_value = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    purchase_date = db.Column(db.DateTime)
    purchase_nav = db.Column(db.Float)
    last_sync_date = db.Column(db.DateTime, default=datetime.now)
    isin = db.Column(db.String(20))
    fund_name = db.Column(db.String(200))
    holding_type = db.Column(db.String(20), default="REGULAR")
