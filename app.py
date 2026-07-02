import os
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, request, session, jsonify, flash
from models import db, Member, Holding, MetalRate, AppUser, Transaction, SIP, WealthReport

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'neptune.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'neptune-wealth-demo-secret'

db.init_app(app)


def seed_data():
    """Populate dummy data matching the screenshots so the UI has something to show."""
    db.create_all()

    # Create App User if not exists
    if AppUser.query.first() is None:
        db.session.add(AppUser(
            pin="1234", 
            name="Mohammed Gulamabbas Sakarwala", 
            last_login=datetime(2026, 5, 5, 8, 43),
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
                initial="D"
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
                initial="M"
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
                initial="T"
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
                initial="T"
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
                initial="Y"
            ),
        ]
        db.session.add_all(members)
        db.session.commit()

        # Add holdings for each member
        holdings_data = [
            {"member_id": 2, "fund_name": "HDFC Mid-Cap Opportunities Fund", "units": 1250.75, "nav": 345.20, "current_value": 431759, "invested_value": 412500},
            {"member_id": 2, "fund_name": "SBI Bluechip Fund", "units": 875.50, "nav": 512.45, "current_value": 448650, "invested_value": 425000},
            {"member_id": 2, "fund_name": "Axis Growth Opportunities Fund", "units": 320.25, "nav": 785.30, "current_value": 251530, "invested_value": 240000},
            {"member_id": 1, "fund_name": "ICICI Prudential Technology Fund", "units": 680.40, "nav": 425.60, "current_value": 289578, "invested_value": 275000},
            {"member_id": 1, "fund_name": "Kotak Emerging Equity Fund", "units": 920.35, "nav": 298.75, "current_value": 274954, "invested_value": 265000},
            {"member_id": 3, "fund_name": "SBI Small Cap Fund", "units": 410.80, "nav": 580.20, "current_value": 238346, "invested_value": 245000},
            {"member_id": 3, "fund_name": "Mirae Asset Large Cap Fund", "units": 750.20, "nav": 425.50, "current_value": 319210, "invested_value": 325000},
            {"member_id": 4, "fund_name": "Parag Parikh Flexi Cap Fund", "units": 1800.50, "nav": 425.75, "current_value": 766562, "invested_value": 770000},
            {"member_id": 4, "fund_name": "DSP Midcap Fund", "units": 525.75, "nav": 315.20, "current_value": 165716, "invested_value": 168000},
            {"member_id": 5, "fund_name": "UTI Nifty Index Fund", "units": 850.60, "nav": 285.40, "current_value": 242761, "invested_value": 238000},
        ]
        
        for h in holdings_data:
            holding = Holding(**h)
            db.session.add(holding)
        
        db.session.commit()

        # Add sample transactions
        transactions = [
            {"member_id": 2, "type": "BUY", "fund_name": "HDFC Mid-Cap Opportunities Fund", "amount": 125000, "units": 362.32, "nav": 345.20, "date": datetime(2026, 1, 15)},
            {"member_id": 2, "type": "BUY", "fund_name": "SBI Bluechip Fund", "amount": 100000, "units": 195.14, "nav": 512.45, "date": datetime(2026, 1, 20)},
            {"member_id": 2, "type": "SIP", "fund_name": "Axis Growth Opportunities Fund", "amount": 25000, "units": 31.84, "nav": 785.30, "date": datetime(2026, 2, 5)},
            {"member_id": 2, "type": "SIP", "fund_name": "HDFC Mid-Cap Opportunities Fund", "amount": 25000, "units": 72.43, "nav": 345.20, "date": datetime(2026, 3, 5)},
            {"member_id": 1, "type": "BUY", "fund_name": "ICICI Prudential Technology Fund", "amount": 150000, "units": 352.45, "nav": 425.60, "date": datetime(2026, 2, 10)},
            {"member_id": 3, "type": "BUY", "fund_name": "SBI Small Cap Fund", "amount": 200000, "units": 344.71, "nav": 580.20, "date": datetime(2026, 1, 25)},
        ]
        
        for t in transactions:
            transaction = Transaction(**t)
            db.session.add(transaction)
        
        db.session.commit()

        # Add SIP data
        sips = [
            {"member_id": 2, "fund_name": "Axis Growth Opportunities Fund", "amount": 25000, "frequency": "MONTHLY", "next_date": datetime(2026, 6, 5), "status": "ACTIVE"},
            {"member_id": 2, "fund_name": "HDFC Mid-Cap Opportunities Fund", "amount": 25000, "frequency": "MONTHLY", "next_date": datetime(2026, 6, 5), "status": "ACTIVE"},
            {"member_id": 4, "fund_name": "Parag Parikh Flexi Cap Fund", "amount": 15000, "frequency": "MONTHLY", "next_date": datetime(2026, 6, 15), "status": "ACTIVE"},
        ]
        
        for s in sips:
            sip = SIP(**s)
            db.session.add(sip)
        
        db.session.commit()

        # Add wealth report data
        wealth_reports = [
            {"member_id": 2, "year": 2020, "total_assets": 2450000, "investments": 2150000, "savings": 300000},
            {"member_id": 2, "year": 2021, "total_assets": 2685000, "investments": 2350000, "savings": 335000},
            {"member_id": 2, "year": 2022, "total_assets": 2792000, "investments": 2520000, "savings": 272000},
            {"member_id": 2, "year": 2023, "total_assets": 2845000, "investments": 2600000, "savings": 245000},
            {"member_id": 2, "year": 2024, "total_assets": 2861420, "investments": 2615000, "savings": 246420},
        ]
        
        for w in wealth_reports:
            report = WealthReport(**w)
            db.session.add(report)
        
        db.session.commit()


@app.route('/')
def root():
    if session.get('verified'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('signin'))


@app.route('/signin', methods=['GET', 'POST'])
def signin():
    if request.method == 'POST':
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        # Demo authentication - accepts any email with password 'demo123'
        if password == 'demo123':
            session['verified'] = True
            session['user_email'] = email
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
        
        # Store in session for demo
        session['signup_name'] = name
        session['signup_email'] = email
        session['signup_phone'] = phone
        session['verified'] = True
        
        # In a real app, you'd save to database here
        
        flash('Account created successfully!', 'success')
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


@app.route('/dashboard')
def dashboard():
    if not session.get('verified'):
        return redirect(url_for('signin'))
    gold = MetalRate.query.filter_by(metal="GOLD").first()
    silver = MetalRate.query.filter_by(metal="SILVER").first()
    members = Member.query.all()
    current_value = sum(m.current_value for m in members)
    invested = sum(m.investment_cost for m in members)
    total_pl = sum(m.total_profit_loss for m in members)
    abs_return = round((total_pl / invested) * 100, 2) if invested else 0
    day_change = -45398.63
    day_change_pct = -0.61
    
    # Get recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.date.desc()).limit(5).all()
    
    return render_template('dashboard.html', 
                          gold=gold, 
                          silver=silver,
                          current_value=current_value, 
                          invested=invested,
                          total_pl=total_pl, 
                          abs_return=abs_return,
                          day_change=day_change, 
                          day_change_pct=day_change_pct,
                          xirr=round(sum(m.xirr for m in members) / len(members), 2) if members else 0,
                          recent_transactions=recent_transactions)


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
    
    # Get active SIPs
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
    return render_template('member_detail.html', member=member, holdings=holdings, 
                          transactions=transactions, sips=sips)


@app.route('/transact')
def transact():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    members = Member.query.all()
    return render_template('transact.html', members=members)


@app.route('/api/transaction', methods=['POST'])
def create_transaction():
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    data = request.get_json()
    member_id = data.get('member_id')
    fund_name = data.get('fund_name')
    amount = data.get('amount')
    nav = data.get('nav', 0)
    
    if not all([member_id, fund_name, amount]):
        return jsonify(success=False, message="Missing required fields"), 400
    
    # Calculate units
    units = amount / nav if nav > 0 else 0
    
    # Create transaction
    transaction = Transaction(
        member_id=member_id,
        type="BUY",
        fund_name=fund_name,
        amount=amount,
        units=units,
        nav=nav,
        date=datetime.now()
    )
    db.session.add(transaction)
    
    # Update member's investment
    member = Member.query.get(member_id)
    if member:
        member.investment_cost += amount
        member.current_value += amount  # Simplified for demo
        member.total_profit_loss = member.current_value - member.investment_cost
        member.absolute_return = round((member.total_profit_loss / member.investment_cost) * 100, 2) if member.investment_cost > 0 else 0
    
    db.session.commit()
    
    return jsonify(success=True, message="Transaction completed successfully")


@app.route('/wealth-report')
def wealth_report():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    
    # Get wealth data for all members
    members = Member.query.all()
    wealth_data = []
    
    for member in members:
        reports = WealthReport.query.filter_by(member_id=member.id).order_by(WealthReport.year).all()
        if reports:
            wealth_data.append({
                'member': member,
                'reports': reports
            })
    
    # Get all wealth reports for chart
    all_reports = WealthReport.query.order_by(WealthReport.year).all()
    years = sorted(set([r.year for r in all_reports]))
    
    return render_template('wealth_report.html', 
                          wealth_data=wealth_data, 
                          all_reports=all_reports,
                          years=years)


@app.route('/live-sip')
def live_sip():
    if not session.get('verified'):
        return redirect(url_for('pin_screen'))
    
    active_sips = SIP.query.filter_by(status='ACTIVE').all()
    members = Member.query.all()
    
    return render_template('live_sip.html', 
                          active_sips=active_sips, 
                          members=members)


@app.route('/api/sip', methods=['POST'])
def create_sip():
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    data = request.get_json()
    member_id = data.get('member_id')
    fund_name = data.get('fund_name')
    amount = data.get('amount')
    frequency = data.get('frequency', 'MONTHLY')
    
    if not all([member_id, fund_name, amount]):
        return jsonify(success=False, message="Missing required fields"), 400
    
    sip = SIP(
        member_id=member_id,
        fund_name=fund_name,
        amount=amount,
        frequency=frequency,
        next_date=datetime.now() + timedelta(days=30),
        status='ACTIVE'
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


@app.route('/api/sip/<int:sip_id>/resume', methods=['POST'])
def resume_sip(sip_id):
    if not session.get('verified'):
        return jsonify(success=False, message="Not authenticated"), 401
    
    sip = SIP.query.get(sip_id)
    if sip:
        sip.status = 'ACTIVE'
        db.session.commit()
        return jsonify(success=True, message="SIP resumed")
    return jsonify(success=False, message="SIP not found"), 404


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('signin'))


with app.app_context():
    seed_data()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
