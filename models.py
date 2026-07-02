from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class AppUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pin = db.Column(db.String(4), nullable=False, default="1234")
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    last_login = db.Column(db.DateTime)


class MetalRate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    metal = db.Column(db.String(10), nullable=False)
    rate = db.Column(db.Float, nullable=False)
    change = db.Column(db.Float, nullable=False)
    change_pct = db.Column(db.Float, nullable=False)


class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    pan = db.Column(db.String(20), nullable=False)
    is_family_head = db.Column(db.Boolean, default=False)
    initial = db.Column(db.String(1), default="M")
    investment_cost = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    absolute_return = db.Column(db.Float, default=0)
    xirr = db.Column(db.Float, default=0)
    div_pr_bonus = db.Column(db.Float, default=0)
    total_profit_loss = db.Column(db.Float, default=0)

    holdings = db.relationship('Holding', backref='member', lazy=True)
    transactions = db.relationship('Transaction', backref='member', lazy=True)
    sips = db.relationship('SIP', backref='member', lazy=True)
    wealth_reports = db.relationship('WealthReport', backref='member', lazy=True)


class Holding(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    fund_name = db.Column(db.String(200), nullable=False)
    units = db.Column(db.Float, default=0)
    nav = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    invested_value = db.Column(db.Float, default=0)


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # BUY, SELL, SIP
    fund_name = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    units = db.Column(db.Float, default=0)
    nav = db.Column(db.Float, default=0)
    date = db.Column(db.DateTime, default=datetime.now)


class SIP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    fund_name = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    frequency = db.Column(db.String(20), default='MONTHLY')
    next_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='ACTIVE')  # ACTIVE, PAUSED, COMPLETED


class WealthReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    total_assets = db.Column(db.Float, default=0)
    investments = db.Column(db.Float, default=0)
    savings = db.Column(db.Float, default=0)
