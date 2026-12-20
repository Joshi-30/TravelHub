from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path
from datetime import date
import sqlite3, os, uuid

# Local demo storage. AWS configuration hooks are documented in README.md.
BASE = Path(__file__).resolve().parent
DB_PATH = BASE / 'travelhub.db'
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'change-this-demo-key-before-deploying')
DESTINATIONS = [
 {'id':'bali','name':'Bali, Indonesia','country':'Indonesia','style':'Island escape','days':6,'price':899,'rating':'4.9','image':'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=1200&q=85','description':'Slow mornings, emerald rice terraces, and warm island evenings.'},
 {'id':'kyoto','name':'Kyoto, Japan','country':'Japan','style':'Culture & temples','days':5,'price':1240,'rating':'4.8','image':'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1200&q=85','description':'Lantern-lit lanes, quiet gardens, and centuries of stories.'},
 {'id':'amalfi','name':'Amalfi Coast, Italy','country':'Italy','style':'Coastal escape','days':7,'price':1580,'rating':'4.9','image':'https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=1200&q=85','description':'Sun-washed villages, sparkling water, and long lunches.'},
 {'id':'ladakh','name':'Ladakh, India','country':'India','style':'Mountain adventure','days':7,'price':420,'rating':'4.9','image':'https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1200&q=85','description':'High passes, wide skies, and unforgettable Himalayan trails.'},
 {'id':'marrakech','name':'Marrakech, Morocco','country':'Morocco','style':'City & culture','days':4,'price':760,'rating':'4.7','image':'https://images.unsplash.com/photo-1539020140153-e479b8c22e70?auto=format&fit=crop&w=1200&q=85','description':'Colorful souks, courtyard riads, and fragrant evening markets.'},
 {'id':'iceland','name':'South Coast, Iceland','country':'Iceland','style':'Nature & adventure','days':6,'price':1890,'rating':'4.9','image':'https://images.unsplash.com/photo-1476610182048-b716b8518aae?auto=format&fit=crop&w=1200&q=85','description':'Waterfalls, black-sand beaches, and otherworldly landscapes.'},
]
def connect():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
    with connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY, user_id INTEGER, destination_id TEXT, destination TEXT, guest_name TEXT, email TEXT, travel_date TEXT, guests INTEGER, total REAL, status TEXT DEFAULT "Confirmed", created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
init_db()
def login_required(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        if not session.get('user_id'):
            flash('Please sign in to continue.', 'info'); return redirect(url_for('login', next=request.path))
        return fn(*args,**kwargs)
    return wrapped
@app.context_processor
def common(): return {'today':date.today().isoformat()}
@app.get('/')
def index():
    q=request.args.get('q','').strip().lower(); category=request.args.get('category','All')
    trips=[d for d in DESTINATIONS if (not q or q in (d['name']+' '+d['country']+' '+d['style']).lower()) and (category=='All' or category.lower() in d['style'].lower())]
    return render_template('index.html',destinations=trips,query=q,category=category)
@app.get('/destination/<destination_id>')
def destination(destination_id):
    d=next((x for x in DESTINATIONS if x['id']==destination_id),None)
    if not d: return render_template('404.html'),404
    return render_template('destination.html',destination=d)
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        if not name or '@' not in email or len(password)<8:
            flash('Enter your name, a valid email, and a password of at least 8 characters.','error')
        else:
            try:
                with connect() as c: cur=c.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email,generate_password_hash(password)))
                session.update(user_id=cur.lastrowid,user_name=name); return redirect(url_for('index'))
            except sqlite3.IntegrityError: flash('An account with that email already exists.','error')
    return render_template('register.html')
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        with connect() as c: user=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if user and check_password_hash(user['password_hash'],password):
            session.update(user_id=user['id'],user_name=user['name']); return redirect(request.args.get('next') or url_for('index'))
        flash('Email or password was not recognized.','error')
    return render_template('login.html')
@app.get('/logout')
def logout(): session.clear(); return redirect(url_for('index'))
@app.route('/book/<destination_id>',methods=['GET','POST'])
@login_required
def book(destination_id):
    d=next((x for x in DESTINATIONS if x['id']==destination_id),None)
    if not d: return render_template('404.html'),404
    if request.method=='POST':
        guest=request.form.get('guest','').strip(); email=request.form.get('email','').strip(); travel_date=request.form.get('travel_date',''); guests=request.form.get('guests','1')
        try:
            guests=int(guests)
            if not guest or '@' not in email or not travel_date or travel_date<date.today().isoformat() or not 1<=guests<=12: raise ValueError()
        except ValueError: flash('Check your details, date, and traveller count (1–12).','error'); return render_template('booking.html',destination=d)
        booking_id='TH-'+uuid.uuid4().hex[:8].upper(); total=d['price']*guests
        with connect() as c: c.execute('INSERT INTO bookings(id,user_id,destination_id,destination,guest_name,email,travel_date,guests,total) VALUES(?,?,?,?,?,?,?,?,?)',(booking_id,session['user_id'],d['id'],d['name'],guest,email,travel_date,guests,total))
        # AWS SNS integration hook: publish a confirmation message here when configured.
        return redirect(url_for('confirmation',booking_id=booking_id))
    return render_template('booking.html',destination=d)
@app.get('/confirmation/<booking_id>')
@login_required
def confirmation(booking_id):
    with connect() as c: booking=c.execute('SELECT * FROM bookings WHERE id=? AND user_id=?',(booking_id,session['user_id'])).fetchone()
    if not booking: return render_template('404.html'),404
    return render_template('confirmation.html',booking=booking)
@app.get('/my-trips')
@login_required
def my_trips():
    with connect() as c: bookings=c.execute('SELECT * FROM bookings WHERE user_id=? ORDER BY created_at DESC',(session['user_id'],)).fetchall()
    return render_template('my_trips.html',bookings=bookings)
@app.get('/health')
def health(): return {'status':'ok'}
if __name__=='__main__': app.run(host='127.0.0.1',port=5000,debug=True)
