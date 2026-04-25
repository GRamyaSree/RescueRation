
#import qrcode

from io import BytesIO
from weasyprint import HTML

from sqlalchemy import extract, func
from flask import jsonify, request
import calendar

from datetime import datetime, timedelta
from collections import Counter, defaultdict

from flask import Flask, flash, render_template, request, redirect, url_for, session

from flask import render_template, make_response
import os


app = Flask(__name__)
app.secret_key = os.urandom(24)
from flask_sqlalchemy import SQLAlchemy
from flask import get_flashed_messages



# Replace with your actual DB config
app.config['SQLALCHEMY_DATABASE_URI'] = '#your database url here'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

from sqlalchemy import or_, and_

# Step 5: Define Model
class ContactForm(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

# Database model for User
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(100), nullable=False)  # Add password field
    role = db.Column(db.String(50), nullable=False)
    donor_type = db.Column(db.String(50), nullable=True)  # Only relevant if role is 'donor'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
class FoodDonation(db.Model):
    __tablename__ = 'food_donations'

    id = db.Column(db.Integer, primary_key=True)
    donation_target = db.Column(db.String(50), nullable=False)
    food_type = db.Column(db.String(100), nullable=False)
    food_name = db.Column(db.String(100))
    is_specific_animal_targeted = db.Column(db.Boolean, default=False)
    specific_animal = db.Column(db.String(100))
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    prep_date = db.Column(db.DateTime, nullable=False)
    expiry_date = db.Column(db.DateTime, nullable=False)
    is_vegetarian = db.Column(db.Enum('Yes','No','Mixed'), nullable=False)
    food_origin = db.Column(db.String(200), nullable=False)
    food_origin_other = db.Column(db.String(200))
    refrigerated = db.Column(db.Boolean, default=False)
    needs_transport_refrigeration = db.Column(db.Boolean, default=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    contact_method = db.Column(db.String(50), nullable=False)
    notes = db.Column(db.Text)
    address1 = db.Column(db.String(200), nullable=False)
    address2 = db.Column(db.String(200))
    state = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    zip_code = db.Column(db.String(20), nullable=False)
    pickup_time = db.Column(db.DateTime, nullable=False)
    confirm_safe = db.Column(db.Boolean, default=False)
    agree_terms = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class MonthlyHero(db.Model):
    __tablename__ = 'monthly_heroes'
    
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    hero_name = db.Column(db.String(255), nullable=False)
    donations = db.Column(db.Integer, default=0)
    impact_score = db.Column(db.Float, default=0.0)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('year', 'month', name='unique_year_month'),
    )

    def __repr__(self):
        return f'<MonthlyHero {self.year}-{self.month}: {self.hero_name}>'

class EmergencyAlert(db.Model):
    __tablename__ = 'emergency_alerts'

    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.Enum('Human', 'Animal'), nullable=False)
    urgency = db.Column(db.Enum('High', 'Medium', 'Low'), nullable=False)
    food_needed = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.String(100))
    location = db.Column(db.Text, nullable=False)
    contact_info = db.Column(db.String(255))
    needed_by = db.Column(db.DateTime)
    description = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Optional: relationship with User
    creator = db.relationship('User', backref=db.backref('emergency_alerts', lazy=True))

    def __repr__(self):
        return f'<EmergencyAlert {self.alert_type} - {self.urgency} - {self.food_needed}>'

class BachelorSaleItem(db.Model):
    __tablename__ = 'bachelor_sale_items'
    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey('food_donations.id'), nullable=False)
    food_type = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    prep_date = db.Column(db.Date, nullable=False)
    expiry_date = db.Column(db.Date, nullable=False)
    cost_price = db.Column(db.Float, nullable=False)
    is_sold_out = db.Column(db.Boolean, default=False)  # Add this line
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    donation = db.relationship('FoodDonation', backref='bachelor_items')


class PurchaseRequest(db.Model):
    __tablename__ = 'purchase_requests'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('bachelor_sale_items.id'), nullable=False)
    status = db.Column(db.Enum('pending', 'accepted', 'rejected'), default='pending')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='purchase_requests')
    item = db.relationship('BachelorSaleItem', backref='purchase_requests')
    pickup_location = db.Column(db.Text, nullable=True)

class Event(db.Model):
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(100), nullable=False)
    otherType = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    duration = db.Column(db.String(100), nullable=True)
    customDuration = db.Column(db.String(100), nullable=True)
    location = db.Column(db.String(255), nullable=False)
    volunteers = db.Column(db.Integer, nullable=False)
    eligibility = db.Column(db.String(255), nullable=False)
    contact = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.TIMESTAMP, nullable=True, server_default=db.func.current_timestamp())
    required_volunteers = db.Column(db.Integer, nullable=False, default=0)

    def __repr__(self):
        return f'<Event {self.title} on {self.date}>'

class VolunteerEventResponse(db.Model):
    __tablename__ = 'volunteer_event_responses'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    response = db.Column(db.Enum('registered', 'not_interested'), nullable=False)
    responded_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='event_responses')
    event = db.relationship('Event', backref='user_responses')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'event_id', name='unique_user_event_response'),
    )

class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(100), nullable=True)
    receiver = db.Column(db.String(100), nullable=True)
    message = db.Column(db.Text, nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=True)
    option = db.Column(db.String(50), nullable=True)          # chat option: all, volunteers, specific
    sender_type = db.Column(db.String(50), default='volunteer', nullable=True)  # volunteer/admin etc.
    sender_id = db.Column(db.Integer, nullable=True)
    sender_name = db.Column(db.String(100), nullable=True)

    def __repr__(self):
        return f'<ChatMessage id={self.id} sender={self.sender} receiver={self.receiver} message="{self.message[:20]}...">'

class UserPhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    upload_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    user = db.relationship('User', backref='photos')


# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about-content.html')

@app.route('/blog')
def blog():
    return render_template('blog.html')

@app.route('/success-stories')
def success_stories():
    return render_template('success-stories.html')

@app.route('/contact-us', methods=['GET', 'POST'])
def contact_us():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')

        new_contact = ContactForm(
            name=name,
            email=email,
            subject=subject,
            message=message
        )
        db.session.add(new_contact)
        db.session.commit()
        flash("Thank you for contacting us!", "success") 
        return render_template('contact-us.html', success=True)
    
    return render_template('contact-us.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')  # Password input
        role = request.form.get('role')
        donor_type = request.form.get('donorType') if role == 'donor' else None
        
        # Check if email already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please try with a different Email.', 'danger')
            return redirect(url_for('signup'))

        # Create a new user
        new_user = User(
            name=name,
            email=email,
            password=password , # Save password
            role=role,
            donor_type=donor_type
        )

        # Add to the database
        db.session.add(new_user)
        db.session.commit()
        
        # Show success message
        flash("Your account has been created successfully!", "success")
        return redirect(url_for('login'))  # Redirect to the login page or wherever you'd like

    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Check if the user exists in the database
        user = User.query.filter_by(email=email).first()
        
        if user and user.password == password:
            # Store user data in session
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_role'] = user.role
                # Redirect based on user role
            if user.role == 'donor':
                if user.donor_type == 'human':
                    return redirect(url_for('human'))
                elif user.donor_type == 'animal':
                    return redirect(url_for('animal'))
            elif user.role == 'bachelor':
                return redirect(url_for('bachelor'))
            elif user.role == 'volunteer':
                return redirect(url_for('volunteer'))
            elif user.role == 'admin':
                return redirect(url_for('admin'))
        else:
            flash('Invalid email or password!', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/submit_donation', methods=['POST'])
def submit_donation():
    try:
        # Parse and validate numeric/date values
        quantity = float(request.form['quantity'])
        prep_date = datetime.strptime(request.form['prep-date'], '%Y-%m-%dT%H:%M')
        expiry_date = datetime.strptime(request.form['expiry-date'], '%Y-%m-%dT%H:%M')
        pickup_time = datetime.strptime(request.form['pickup-time'], '%Y-%m-%dT%H:%M')

        donation_target = request.form['donation_target']
        is_specific = request.form.get('specificAnimal') == 'yes'
        specific_animal = request.form.get('animalName') if is_specific else None

        # Create the donation object
        donation = FoodDonation(
            donation_target=donation_target,
            food_type=request.form.get('food-type'),
            food_name=request.form.get('foodName'),
            is_specific_animal_targeted=is_specific,
            specific_animal=specific_animal,
            description=request.form['description'],
            quantity=quantity,
            unit=request.form['unit'],
            prep_date=prep_date,
            expiry_date=expiry_date,
            is_vegetarian=request.form['veg'],
            food_origin=request.form['foodOrigin'],
            food_origin_other=request.form.get('otherOrigin'),
            refrigerated=request.form.get('refrigerated', 'no').lower() == 'yes',
            needs_transport_refrigeration=request.form.get('transport-refrigeration', 'no').lower() == 'yes',
            full_name=request.form['fullName'],
            email=request.form['email'],
            phone=request.form['phone'],
            contact_method=request.form.get('contactMethod'),
            notes=request.form.get('notes'),
            address1=request.form['address1'],
            address2=request.form.get('address2'),
            state=request.form['state'],
            city=request.form['city'],
            zip_code=request.form['zip'],
            pickup_time=pickup_time,
            confirm_safe='confirm-safe' in request.form,
            agree_terms='agree-terms' in request.form
        )

        db.session.add(donation)

        try:
            db.session.commit()
            flash("Thank you! Your donation has been submitted.", "success")
        except Exception as db_err:
            db.session.rollback()
            flash("Database error occurred. Please try again.", "error")
            return redirect(request.referrer or url_for('donation'))

        # Redirect based on donation target
        redirect_map = {
            'human': 'donation',
            'animal': 'animaldonation',
            'bachelor': 'bachelordonation',
            'volunteer': 'volunteerdonation',
            'volunteer-animal': 'volunteeranimaldonation',
            'admin': 'admindonation',
            'admin-animal': 'adminanimaldonation'
        }

        return redirect(url_for(redirect_map.get(donation_target, 'donation')))

    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")
        donation_target = request.form.get('donation_target', 'human')
        redirect_map = {
            'human': 'donation',
            'animal': 'animaldonation',
            'bachelor': 'bachelordonation',
            'volunteer': 'volunteerdonation',
            'volunteer-animal': 'volunteeranimaldonation',
            'admin': 'admindonation',
            'admin-animal': 'adminanimaldonation'
        }
        return redirect(url_for(redirect_map.get(donation_target, 'donation')))



@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('home'))  # Redirects to index.html

# Role-based routes for redirection
@app.route('/human')
def human():
    if 'user_name' in session:
        return render_template('human.html', username=session['user_name'])
    return redirect(url_for('login'))


@app.route('/animal')
def animal():
    if 'user_name' in session:
        return render_template('animal.html', username=session['user_name'])
    return redirect(url_for('login'))

@app.route('/bachelor')
def bachelor():
    if 'user_name' in session:
        return render_template('bachelor.html', username=session['user_name'])
    return redirect(url_for('login'))

@app.route('/volunteer')
def volunteer():
    if 'user_name' in session:
        return render_template('volunteer.html', username=session['user_name'])
    return redirect(url_for('login'))

@app.route('/admin')
def admin():
   if 'user_name' in session:
       return render_template('admin.html', username=session['user_name'])
   return redirect(url_for('login'))

@app.route('/wastestats')
def waste_stats():
    return render_template('wastestats.html')  # This serves the iframe content
@app.route('/donation')
def donation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('donation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))


@app.route('/awareness')
def awareness():
    return render_template('awareness.html')


@app.route('/foodwaste')
def foodwaste():
    return render_template('foodwaste.html')


@app.route('/bachelordefaultdashboard')
def bachelordefaultdashboard():
    return render_template('bachelordefaultdashboard.html')

@app.route('/bachelordonation')
def bachelordonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('bachelordonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

@app.route('/bachelorfoodwastetracker')
def bachelorfoodwastetracker():
    return render_template('bachelorfoodwastetracker.html')


@app.route('/bachelorawareness')
def bachelorawareness():
    return render_template('bachelorawareness.html')

@app.route('/volunteerdefault')
def volunteerdefault():
    return render_template('volunteerdefault.html')

@app.route('/volunteerdonation')
def volunteerdonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('volunteerdonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

@app.route('/volunteerfoodtracker')
def volunteerfoodtracker():
    return render_template('volunteerfoodtracker.html')

@app.route('/volunteerawareness')
def volunteerawareness():
    return render_template('volunteerawareness.html')

@app.route('/admindonation')
def admindonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('admindonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

@app.route('/animaldefault')
def animaldefault():
    return render_template('animaldefault.html')


@app.route('/animaldonation')
def animaldonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('animaldonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

@app.route('/animalfoodwaste')
def animalfoodwaste():
    return render_template('animalfoodwaste.html')

@app.route('/animalawareness')
def animalawareness():
    return render_template('animalawareness.html')

@app.route('/my_donations')
def my_donations():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    if not user:
        return redirect(url_for('login'))

    # Get all donations by this user (matched by email)
    donations = FoodDonation.query.filter_by(email=user.email).order_by(FoodDonation.created_at.desc()).all()

    # Determine theme based on the first donation target, default 'human'
    # Determine theme based on first donation's target, or fallback to user role
    if user.donor_type in ["human", "animal"]:
        donation_target = user.donor_type
    elif user.role in ["admin", "volunteer", "bachelor"]:
        donation_target = user.role
    else:
        donation_target = "neutral"  # fallback if role/donor_type is missing


    return render_template('my_donations.html', donations=donations, full_name=user.name, donation_target=donation_target)


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return User.query.get(user_id)

def get_donations_by_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return []
    # Assuming donations are linked by email
    return FoodDonation.query.filter_by(email=user.email).all()

def evaluate_donor_achievements(donations):
    total = len(donations)
    badges = []

    # Example badge rules:
    if total >= 1:
        badges.append('First Donation')
    if total >= 5:
        badges.append('Contributor')
    if total >= 10:
        badges.append('Generous Donor')
    if total >= 20:
        badges.append('Philanthropist')

    return total, badges

@app.route('/certificate')
def certificate():
    donor = get_current_user()
    if donor is None:
        flash("Please login to view your certificate.", "warning")
        return redirect(url_for('login'))

    donations = get_donations_by_user(donor.id)
    total, badges, badge_descriptions = evaluate_donor_achievements(donations)

    # Use most common donation target to theme the certificate
    donation_targets = [donation.donation_target for donation in donations]
    if donor.donor_type in ["human", "animal"]:
        donation_target = donor.donor_type
    elif donor.role in ["admin", "volunteer", "bachelor"]:
        donation_target = donor.role
    else:
        donation_target = "neutral"


    return render_template('certificate.html',
                           full_name=donor.name,
                           total_donations=total,
                           badges=badges,
                           donation_target=donation_target,
                           badge_descriptions=badge_descriptions)




@app.route('/certificate/pdf')
def certificate_pdf():
    donor = get_current_user()
    if donor is None:
        return redirect(url_for('login'))
    
    donations = get_donations_by_user(donor.id)
    donation_targets = [donation.donation_target for donation in donations]
    if donor.donor_type in ["human", "animal"]:
        donation_target = donor.donor_type
    elif donor.role in ["admin", "volunteer", "bachelor"]:
        donation_target = donor.role
    else:
        donation_target = "neutral"


    donations = get_donations_by_user(donor.id)
    total, badges, badge_descriptions = evaluate_donor_achievements(donations)
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    """Generate QR code for verification page
    qr_code_path = f"static/qrcodes/qr_{donor.id}.png"
    qr_data = f"https://yourdomain.com/verify/{donor.id}"

    # Only generate if it doesn't exist
    if not os.path.exists(qr_code_path):
        img = qrcode.make(qr_data)
        os.makedirs(os.path.dirname(qr_code_path), exist_ok=True)
        img.save(qr_code_path)

    html_out = render_template("certificate_download.html",
                               full_name=donor.name,
                               total_donations=total,
                               badges=badges,
                               badge_descriptions=badge_descriptions,
                               current_date=current_date,
                               qr_code_url=qr_code_path)"""
    
    html_out = render_template("certificate_download.html",
                               full_name=donor.name,
                               total_donations=total,
                               badges=badges,
                               donation_target=donation_target,
                               badge_descriptions=badge_descriptions,
                               current_date=current_date)

    pdf_file = BytesIO()
    HTML(string=html_out, base_url=request.root_url).write_pdf(pdf_file)  
    pdf_file.seek(0)

    response = make_response(pdf_file.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=certificate_{donor.name}.pdf'
    return response


def evaluate_donor_achievements(donations, user_signup_date=None):
    """
    donations: list of dicts or objects with keys/attributes:
        - created_at (datetime)
        - quantity (float)
        - refrigerated (int or bool)
        - food_type (str)
        - is_vegetarian (str 'Yes'/'No'/'Mixed')
        - donation_target (str)
        - city (str)
        - confirm_safe (int or bool)  # for consent
    user_signup_date: datetime or None
    """
    badges = []
    badge_descriptions = {}

    total = len(donations)
    if total == 0:
        return total, badges, badge_descriptions

    donation_dates = [d['created_at'] if isinstance(d, dict) else d.created_at for d in donations]
    donation_dates_sorted = sorted(donation_dates)
    
    BADGE_INFO = {
        # Milestone-Based Badges
        "First Donation": "Acknowledges the user’s very first donation.",
        "Contributor": "Recognizes regular contributors with 5 donations.",
        "Generous Donor": "Honors users for significant giving with 10 donations.",
        "Philanthropist": "For donors who’ve made a big difference with 20 donations.",
        "Legend Donor": "Celebrates top-tier donors with exceptional impact at 50+ donations.",

        # Consistency-Based Badges
        "Weekend Warrior": "Consistent weekend donor: donated at least 1 weekend day per month for 3 months.",
        "Monthly Hero": "A steady monthly supporter: donated at least once every month for 6 consecutive months.",
        "Streak Star": "Recognizes short-term commitment: donated weekly for 4 consecutive weeks.",
        "Consistent Donor": "Long-term commitment: donated at least once every week for 8 consecutive weeks.",
        "Quick Giver": "Fast action after joining: made a donation within 24 hours of signup.",

        # Impact-Based Badges
        "Bulk Giver": "For donating a large quantity (>10 kg) in a single donation.",
        "Big Basket": "For very large food donations with quantity ≥ 20 kg in a single donation.",
        "Sensitive Donor": "Cares about safety and nutrition: donated properly labeled perishable food.",
        "Safe Hands": "Encourages proper food storage: donated refrigerated or frozen food at least 5 times.",
        "Non-Perishable Pro": "Honors donors who give stable, long-lasting food 5+ times.",
        "Fresh Food Fan": "Rewards generosity with perishable food: donated fresh food at least 7 times.",
        "Diverse Donor": "Shows variety in donated food types: donated at least 3 different food types.",

        # Special Cause-Based Badges
        "Animal Ally": "Promotes animal welfare: donated food specifically for animals.",
        "Humanitarian": "Committed to human food security: donated food specifically for people.",
        "Local Supporter": "Recognizes support for local community: donated from the same city at least 10 times.",
        "Volunteer Helper": "Acknowledges active participation: donated and consented to pickup at least 3 times.",

        # Special Occasion & Volume Badges
        "Holiday Hero": "Special recognition for donations on or around major holidays.",
        "Donation Marathoner": "Shows burst of generosity: made more than 3 donations in a single day.",
        "Early Bird": "Rewards donors who contribute early in the day (6 AM - 9 AM, 5+ times).",
        "Night Owl": "Recognizes donations made during late hours (8 PM - 11 PM, 3+ times).",
    }

    # --- Milestone-Based Badges ---
    if total >= 1:
        badges.append("First Donation")
    if total >= 5:
        badges.append("Contributor")
    if total >= 10:
        badges.append("Generous Donor")
    if total >= 20:
        badges.append("Philanthropist")
    if total >= 50:
        badges.append("Legend Donor")

    # --- Consistency-Based Badges ---
    import datetime
    from collections import defaultdict, Counter

    weekend_months = defaultdict(bool)
    for dt in donation_dates:
        if dt.weekday() >= 5:
            weekend_months[(dt.year, dt.month)] = True
    if len(weekend_months) >= 3:
        badges.append("Weekend Warrior")

    unique_months = sorted(set((dt.year, dt.month) for dt in donation_dates))
    def consecutive_months(months):
        count = 1
        max_count = 1
        for i in range(1, len(months)):
            y1, m1 = months[i-1]
            y2, m2 = months[i]
            if (y2 == y1 and m2 == m1 + 1) or (y2 == y1 + 1 and m1 == 12 and m2 == 1):
                count += 1
            else:
                count = 1
            max_count = max(max_count, count)
        return max_count
    if consecutive_months(unique_months) >= 6:
        badges.append("Monthly Hero")

    unique_weeks = sorted(set((dt.isocalendar()[0], dt.isocalendar()[1]) for dt in donation_dates))
    def consecutive_weeks(weeks):
        count = 1
        max_count = 1
        for i in range(1, len(weeks)):
            y1, w1 = weeks[i-1]
            y2, w2 = weeks[i]
            if (y2 == y1 and w2 == w1 + 1) or (y2 == y1 + 1 and w1 >= 52 and w2 == 1):
                count += 1
            else:
                count = 1
            max_count = max(max_count, count)
        return max_count
    max_week_streak = consecutive_weeks(unique_weeks)
    if max_week_streak >= 4:
        badges.append("Streak Star")
    if max_week_streak >= 8:
        badges.append("Consistent Donor")

    if user_signup_date:
        for dt in donation_dates:
            if (dt - user_signup_date).total_seconds() <= 24 * 3600:
                badges.append("Quick Giver")
                break

    # --- Impact-Based Badges ---

    if any((d['quantity'] if isinstance(d, dict) else d.quantity) and (d['quantity'] if isinstance(d, dict) else d.quantity) > 10 for d in donations):
        badges.append("Bulk Giver")

    if any((d['quantity'] if isinstance(d, dict) else d.quantity) and (d['quantity'] if isinstance(d, dict) else d.quantity) >= 20 for d in donations):
        badges.append("Big Basket")

    perishable_types = {"fresh", "cooked"}
    if any(
        (d['food_type'] if isinstance(d, dict) else d.food_type) and 
        (d['food_type'] if isinstance(d, dict) else d.food_type).lower() in perishable_types
        for d in donations
    ):
        badges.append("Sensitive Donor")

    refrigerated_count = sum(
        1 for d in donations if (d['refrigerated'] if isinstance(d, dict) else d.refrigerated) in [1, True]
    )
    if refrigerated_count >= 5:
        badges.append("Safe Hands")

    non_perishable_count = sum(
        1 for d in donations if (d['food_type'] if isinstance(d, dict) else d.food_type) and (d['food_type'] if isinstance(d, dict) else d.food_type).lower() == "dry"
    )
    if non_perishable_count >= 5:
        badges.append("Non-Perishable Pro")

    fresh_count = sum(
        1 for d in donations if (d['food_type'] if isinstance(d, dict) else d.food_type) and (d['food_type'] if isinstance(d, dict) else d.food_type).lower() == "fresh"
    )
    if fresh_count >= 7:
        badges.append("Fresh Food Fan")

    food_types = set(
        (d['food_type'] if isinstance(d, dict) else d.food_type).lower()
        for d in donations if (d['food_type'] if isinstance(d, dict) else d.food_type)
    )
    if len(food_types) >= 3:
        badges.append("Diverse Donor")

    animal_count = sum(
        1 for d in donations if (d['donation_target'] if isinstance(d, dict) else d.donation_target) and (d['donation_target'] if isinstance(d, dict) else d.donation_target).lower() == "animal"
    )
    if animal_count >= 1:
        badges.append("Animal Ally")

    human_count = sum(
        1 for d in donations if (d['donation_target'] if isinstance(d, dict) else d.donation_target) and (d['donation_target'] if isinstance(d, dict) else d.donation_target).lower() == "human"
    )
    if human_count >= 1:
        badges.append("Humanitarian")

    city_counts = defaultdict(int)
    for d in donations:
        city = d['city'] if isinstance(d, dict) else d.city
        if city:
            city_counts[city] += 1
    if any(count >= 10 for count in city_counts.values()):
        badges.append("Local Supporter")

    volunteer_count = sum(
        1 for d in donations if (d['confirm_safe'] if isinstance(d, dict) else d.confirm_safe) in [1, True]
    )
    if volunteer_count >= 3:
        badges.append("Volunteer Helper")

    major_holidays = {(12, 25), (11, 26), (1, 1)}  # Christmas, Thanksgiving approx, New Year
    def is_around_holiday(dt):
        for m, d in major_holidays:
            delta = abs((dt.date() - datetime.date(dt.year, m, d)).days)
            if delta <= 2:
                return True
        return False
    if any(is_around_holiday(dt) for dt in donation_dates):
        badges.append("Holiday Hero")

    day_counts = Counter(dt.date() for dt in donation_dates)
    if any(c > 3 for c in day_counts.values()):
        badges.append("Donation Marathoner")

    early_bird_count = sum(
        1 for d in donations if 6 <= (d['created_at'] if isinstance(d, dict) else d.created_at).hour < 9
    )
    if early_bird_count >= 5:
        badges.append("Early Bird")

    night_owl_count = sum(
        1 for d in donations if 20 <= (d['created_at'] if isinstance(d, dict) else d.created_at).hour < 23
    )
    if night_owl_count >= 3:
        badges.append("Night Owl")

    badge_descriptions = {b: BADGE_INFO[b] for b in badges if b in BADGE_INFO}

    return total, badges, badge_descriptions


@app.route('/leaderboard')
def leaderboard():
    donor = get_current_user()
    if donor is None:
        return redirect(url_for('login'))
    all_users = User.query.all()
    donations = get_donations_by_user(donor.id)
    donation_targets = [donation.donation_target for donation in donations]
    if donor.donor_type in ["human", "animal"]:
        donation_target = donor.donor_type
    elif donor.role in ["admin", "volunteer", "bachelor"]:
        donation_target = donor.role
    else:
        donation_target = "neutral"


    leaderboard_data = []

    for user in all_users:
        # Get user's donations
        donations = FoodDonation.query.filter_by(email=user.email).order_by(FoodDonation.created_at.desc()).all()
        donation_count = len(donations)

        # If donations exist, take the latest date
        last_donation = donations[0].created_at.strftime("%Y-%m-%d") if donations else "N/A"

        # Impact score formula (can be updated later)
        impact_score = donation_count * 10

        leaderboard_data.append({
            'name': user.name,
            'donations': donation_count,
            'last_donation': last_donation,
            'impact_score': impact_score,
            'member_since': user.created_at.strftime("%Y-%m-%d")
        })

    # Sort all by impact_score (highest first)
    leaderboard_data.sort(key=lambda x: x['impact_score'], reverse=True)

    # Assign ranks
    for index, entry in enumerate(leaderboard_data, start=1):
        entry['rank'] = index

    return render_template('leaderboard.html', donation_target=donation_target,leaderboard_data=leaderboard_data)


def get_monthly_hero(month=None, year=None):
    # Default to current month/year if not provided
    now = datetime.now()
    current_month = month or now.month
    current_year = year or now.year

    # Query for hero of the given month
    donation_counts = (
        db.session.query(
            FoodDonation.email,
            func.count(FoodDonation.id).label("donation_count")
        )
        .filter(
            extract('month', FoodDonation.created_at) == current_month,
            extract('year', FoodDonation.created_at) == current_year
        )
        .group_by(FoodDonation.email)
        .order_by(func.count(FoodDonation.id).desc())
        .first()
    )

    if not donation_counts:
        return None

    user = User.query.filter_by(email=donation_counts.email).first()

    return {
        "name": user.name,
        "email": user.email,
        "donations": donation_counts.donation_count,
        "impact_score": donation_counts.donation_count * 10,
        "member_since": user.created_at.strftime('%B %Y'),
    }

@app.route("/monthly_hero")
def show_monthly_hero():
    donor = get_current_user()
    if donor is None:
        return redirect(url_for('login'))

    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)

    # Try to get donation_target from query string first
    donation_target = request.args.get('donation_target')
    
    if not donation_target:
        # Fallback: infer from donation history
        donations = get_donations_by_user(donor.id)
        donation_targets = [donation.donation_target for donation in donations]
        if donor.donor_type in ["human", "animal"]:
            donation_target = donor.donor_type
        elif donor.role in ["admin", "volunteer", "bachelor"]:
            donation_target = donor.role
        else:
            donation_target = "neutral"


    hero = get_monthly_hero(month=month, year=year)
    now = datetime.now()

    return render_template(
        "monthly_hero.html",
        hero=hero,
        month_name=calendar.month_name[month],
        year=year,
        month=month,
        now=now,
        datetime=datetime,
        calendar=calendar,
        donation_target=donation_target
    )


def add_monthly_hero(year, month, hero_name, donations=0, impact_score=0.0, description=None):
    try:
        existing_hero = MonthlyHero.query.filter_by(year=year, month=month).first()
        if existing_hero:
            # Update fields
            existing_hero.hero_name = hero_name
            existing_hero.donations = donations
            existing_hero.impact_score = impact_score
            existing_hero.description = description
            existing_hero.updated_at = datetime.utcnow()
            db.session.commit()
            print(f"Updated Monthly Hero: {hero_name} for {year}-{month}")
            return existing_hero

        # Create new MonthlyHero object
        new_hero = MonthlyHero(
            year=year,
            month=month,
            hero_name=hero_name,
            donations=donations,
            impact_score=impact_score,
            description=description,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.session.add(new_hero)
        db.session.commit()
        print(f"Added Monthly Hero: {hero_name} for {year}-{month}")
        return new_hero

    except Exception as e:
        db.session.rollback()
        print("Error inserting/updating monthly hero:", e)
        return None

@app.route('/monthly_hero_api')
def monthly_hero_api():
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    if not year or not month:
        return jsonify({'error': 'Missing year or month'}), 400

    hero = MonthlyHero.query.filter_by(year=year, month=month).first()

    if hero:
        hero_data = {
            'hero_name': hero.hero_name,
            'donations': hero.donations,
            'impact_score': hero.impact_score,
            'description': hero.description or '',
        }
    else:
        hero_data = None

    return jsonify(hero=hero_data)

@app.route('/foodemergency')
def foodemergency():
    return render_template('foodemergency.html')

@app.route('/submit_emergency_alert', methods=['POST'])
def submit_emergency_alert():
    if 'user_id' not in session:
        flash("You must be logged in to submit an alert.", "danger")
        return redirect(url_for('login'))  # Or your login route

    try:
        new_alert = EmergencyAlert(
            alert_type=request.form['alert_type'],
            urgency=request.form['urgency'],
            food_needed=request.form['food_needed'],
            quantity=request.form.get('quantity'),
            location=request.form['location'],
            contact_info=request.form.get('contact_info'),
            needed_by=datetime.strptime(request.form['needed_by'], "%Y-%m-%dT%H:%M") if request.form.get('needed_by') else None,
            description=request.form.get('description'),
            created_by=session['user_id']  # user_id from session
        )
        db.session.add(new_alert)
        db.session.commit()
        flash("Emergency alert submitted successfully!", "success")
        return redirect(url_for('foodemergency'))  # Or wherever you want to redirect
    except Exception as e:
        db.session.rollback()
        flash(f"Error submitting alert: {str(e)}", "danger")
        return redirect(url_for('foodemergency'))  # or render_template with form again 

@app.route('/foodalertshow')
def foodalertshow():
    donor = get_current_user()
    if donor is None:
        return redirect(url_for('login'))
    if 'user_id' not in session:
        flash("You must be logged in to view alerts.", "danger")
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    donations = get_donations_by_user(donor.id)
    donation_targets = [donation.donation_target for donation in donations]
    if user.donor_type in ["human", "animal"]:
        donation_target = user.donor_type
    elif user.role in ["admin", "volunteer", "bachelor"]:
        donation_target = user.role
    else:
        donation_target = "neutral"  # fallback if role/donor_type is missing



    if user.role == 'volunteer':
        raw_alerts = EmergencyAlert.query.all()
    elif user.role == 'donor':
        if user.donor_type:
            raw_alerts = EmergencyAlert.query.filter_by(alert_type=user.donor_type.title()).all()
        else:
            raw_alerts = []
    else:
        flash("Access denied.", "danger")
        return redirect(url_for('foodalertshow'))

    # 1. Filter out expired alerts
    valid_alerts = [
        alert for alert in raw_alerts
        if not alert.needed_by or alert.needed_by >= datetime.now()
    ]

    # 2. Sort by urgency (High > Medium > Low), then by creation date (descending)
    urgency_priority = {'High': 0, 'Medium': 1, 'Low': 2}
    alerts = sorted(
        valid_alerts,
        key=lambda a: (
            urgency_priority.get(a.urgency, 3),
            -a.created_at.timestamp() if a.created_at else 0
        )
    )

    return render_template('foodalertshow.html', alerts=alerts, donation_target=donation_target)

@app.route('/donation_records')
def donation_records():
    human_donations = FoodDonation.query.filter(
        FoodDonation.donation_target.in_(['human', 'volunteer', 'bachelor', 'admin'])
    ).order_by(FoodDonation.created_at.desc()).all()

    animal_donations = FoodDonation.query.filter(
        FoodDonation.donation_target.in_(['animal', 'volunteer-animal', 'admin-animal'])
    ).order_by(FoodDonation.created_at.desc()).all()

    return render_template('donation_records.html',
                           human_donations=human_donations,
                           animal_donations=animal_donations)


@app.route('/mark_for_bachelor_sale', methods=['POST'])
def mark_for_bachelor_sale():
    donation_id = int(request.form['donation_id'])  # Convert to int
    cost_price = request.form['cost_price']

    donation = FoodDonation.query.get(donation_id)
    if donation and donation.donation_target.strip().capitalize() in ['Human', 'Bachelor', 'Volunteer', 'Admin']:

        # Optional: Check if already marked
        already_marked = BachelorSaleItem.query.filter_by(donation_id=donation_id).first()
        if already_marked:
            flash("This donation is already marked for Bachelor Sale.", "error")
            return redirect(url_for('donation_records'))

        bachelor_item = BachelorSaleItem(
            donation_id=donation.id,
            food_type=donation.food_type,
            quantity=donation.quantity,
            unit=donation.unit,
            city=donation.city,
            prep_date=donation.prep_date,
            expiry_date=donation.expiry_date,
            cost_price=cost_price,
            created_at=datetime.utcnow()
        )
        db.session.add(bachelor_item)
        db.session.commit()
        flash("Donation item marked for bachelor sale.", "success")
    else:
        flash("Invalid donation ID or not a Human donation.", "error")
    
    return redirect(url_for('donation_records'))


from datetime import datetime, time, date

@app.route('/bachelorfoodpurchase')
def bachelorfoodpurchase():
    user_id = session.get('user_id')
    now = datetime.now()  # Full datetime with time

    if user_id:
        items = BachelorSaleItem.query.all()
        requested_purchase_requests = PurchaseRequest.query.filter_by(user_id=user_id).all()
    else:
        items = BachelorSaleItem.query.filter_by(is_sold_out=False).all()
        requested_purchase_requests = []

    requested_item_ids = [req.item_id for req in requested_purchase_requests]
    user_requests_by_item = {req.item_id: req for req in requested_purchase_requests}

    # Precompute expiry_datetime for each item to avoid type errors in template
    for item in items:
        if isinstance(item.expiry_date, date) and not isinstance(item.expiry_date, datetime):
            # If expiry_date is a date (no time), add time.min (00:00:00)
            item.expiry_datetime = datetime.combine(item.expiry_date, time.min)
        else:
            # Already a datetime object
            item.expiry_datetime = item.expiry_date

    #def get_priority(item):
       # user_request = user_requests_by_item.get(item.id)
        #expiry_datetime = item.expiry_datetime
        # is_expired = expiry_datetime < now

        # if user_request:
        #     if user_request.status == 'accepted':
        #         if user_request.pickup_location:
        #             return 3  # Purchased (priority 4)
        #         elif is_expired:
        #             return 6  # Expired before pickup (priority 6)
        #         else:
        #             return 0  # Enter Pickup Location (priority 1)
        #     elif user_request.status == 'pending':
        #         if is_expired:
        #             return 6  # Expired while pending (priority 6)
        #         else:
        #             return 1  # Requested (priority 2)
        #     elif user_request.status == 'rejected':
        #         return 4  # Rejected (priority 5)

        # if item.is_sold_out:
        #     return 3  # Mark as purchased if it's sold out (fallback)

        # if is_expired:
        #     return 6  # Expired (priority 6)

        # return 2  # Request (Available) (priority 3)

    # Sort items: Most recent first
    items.sort(key=lambda item: -item.created_at.timestamp())


    return render_template(
        'bachelorfoodpurchase.html',
        items=items,
        requested_item_ids=requested_item_ids,
        user_requests_by_item=user_requests_by_item,
        current_user_id=user_id,
        now=now  # Pass full datetime for template comparisons
    )



@app.route('/purchase/<int:item_id>')
def purchase_item(item_id):
    user_id = session.get('user_id')

    if not user_id:
        flash("You must be logged in to make a purchase.", "danger")
        return redirect(url_for('login'))

    item = BachelorSaleItem.query.get(item_id)
    if not item or item.is_sold_out:
        flash("Food item not available.", "danger")
        return redirect(url_for('bachelorfoodpurchase'))

    existing_request = PurchaseRequest.query.filter_by(user_id=user_id, item_id=item_id).first()
    if existing_request:
        flash("You’ve already requested this item.", "warning")
        return redirect(url_for('bachelorfoodpurchase'))

    new_request = PurchaseRequest(user_id=user_id, item_id=item_id, status='pending', timestamp=datetime.utcnow())
    db.session.add(new_request)
    db.session.commit()

    flash("Your request for the food is submitted.", "success")
    return redirect(url_for('bachelorfoodpurchase'))



from datetime import datetime, date, time

@app.route('/adminpurchaseaccept')
def adminpurchaseaccept():
    now = datetime.now()  # current datetime with time

    if 'user_id' not in session:
        flash("Please login as admin.", "danger")
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    if not user or user.role != 'admin':
        flash("Access denied.", "danger")
        return redirect(url_for('dashboard'))

    purchase_requests = PurchaseRequest.query.all()
    item_ids = {pr.item_id for pr in purchase_requests}
    items = BachelorSaleItem.query.filter(BachelorSaleItem.id.in_(item_ids)).all()

    # Convert expiry_date (date) to expiry_datetime (datetime) for all items
    for item in items:
        if isinstance(item.expiry_date, date) and not isinstance(item.expiry_date, datetime):
            item.expiry_datetime = datetime.combine(item.expiry_date, time.min)
        else:
            item.expiry_datetime = item.expiry_date

    def sort_key(pr):
        item = next((i for i in items if i.id == pr.item_id), None)
        is_expired = item and item.expiry_datetime < now
        if pr.status == 'pending' and is_expired:
            return (4, pr.timestamp)
        status_order = {'pending': 0, 'accepted': 1, 'rejected': 2}
        return (status_order.get(pr.status, 3), pr.timestamp)

    sorted_requests = sorted(purchase_requests, key=sort_key)

    data = []
    for pr in sorted_requests:
        user = User.query.get(pr.user_id)
        item = next((i for i in items if i.id == pr.item_id), None)
        detail = FoodDonation.query.get(item.donation_id) if item else None
        data.append({
            'purchase_id': pr.id,
            'request_status': pr.status,
            'timestamp': pr.timestamp,
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
            } if user else {},
            'item': {
                'id': item.id,
                'food_type': item.food_type,
                'quantity': item.quantity,
                'unit': item.unit,
                'city': item.city,
                'cost_price': item.cost_price,
                'prep_date': item.prep_date,
                'expiry_date': item.expiry_datetime,  # Important: use datetime here
                'timestamp': item.created_at
            } if item else {},
            'detail': {
                'description': detail.description,
            } if detail else {}
        })

    return render_template('adminpurchaseaccept.html', requests=data, now=now)




@app.route('/adminpurchaseaccept/<int:purchase_id>', methods=['POST'])
def admin_purchase_action(purchase_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not authorized'}), 401

    user = User.query.get(session['user_id'])
    if not user or user.role != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    action = request.form.get('action')
    pr = PurchaseRequest.query.get(purchase_id)

    if not pr:
        flash("Purchase request not found.", "danger")
        return redirect(url_for('adminpurchaseaccept'))

    if pr.status in ['accepted', 'rejected']:
        flash(f"Purchase request has already been {pr.status}.", "warning")
        return redirect(url_for('adminpurchaseaccept'))

    item = BachelorSaleItem.query.get(pr.item_id)  # Move this up

    if action == 'accept':
        pr.status = 'accepted'

        # Reject all other pending requests for the same item
        other_requests = PurchaseRequest.query.filter(
            PurchaseRequest.item_id == pr.item_id,
            PurchaseRequest.id != pr.id,
            PurchaseRequest.status == 'pending'
        ).all()
        for other_pr in other_requests:
            other_pr.status = 'rejected'
        
        # Mark the item as sold out
        if item:
            item.is_sold_out = True

    elif action == 'reject':
        pr.status = 'rejected'
    else:
        flash("Invalid action.", "danger")
        return redirect(url_for('adminpurchaseaccept'))

    db.session.commit()
    flash(f"Purchase request {action}ed successfully.", "success")
    return redirect(url_for('adminpurchaseaccept'))



@app.route('/bachelor_purchase_location/<int:purchase_id>', methods=['GET', 'POST'])
def bachelor_purchase_location(purchase_id):
    request_data = PurchaseRequest.query.get(purchase_id)

    if not request_data:
        return "Invalid request ID", 404

    # Only allow the owner to see this page
    user_id = session.get('user_id')
    if not user_id or request_data.user_id != user_id:
        flash("Unauthorized access.", "danger")
        return redirect(url_for('bachelorfoodpurchase'))

    if request_data.status == 'accepted':
        if request.method == 'POST':
            pickup_location = request.form.get('pickup_location')
            if pickup_location:
                request_data.pickup_location = pickup_location
                db.session.commit()
                flash("Pickup location saved successfully.", "success")
                return redirect(url_for('bachelorfoodpurchase'))
            else:
                flash("Please enter a valid pickup location.", "warning")

    return render_template('bachelorpurchaseLocation.html', request=request_data)


@app.route('/bachelorpastpurchases')
def bachelorpastpurchases():
    if 'user_id' not in session:
        flash("Please log in to view your past purchases.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)

    if not user or user.role != 'bachelor':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    # Fetch past requests (accepted and rejected only)
    past_requests = PurchaseRequest.query.filter_by(user_id=user_id).filter(
        PurchaseRequest.status.in_(['accepted', 'rejected']),
        PurchaseRequest.pickup_location.isnot(None),
        PurchaseRequest.pickup_location != ''
    ).order_by(PurchaseRequest.timestamp.desc()).all()

    data = []
    for pr in past_requests:
        item = BachelorSaleItem.query.get(pr.item_id)
        donation = FoodDonation.query.get(item.donation_id) if item else None

        data.append({
            'food_type': item.food_type if item else '',
            'description': donation.description if item else '',
            #'refrigirated': donation.refrigerated if item else '',
            'is_vegetarian' : donation. is_vegetarian if item else '',
            'quantity': item.quantity if item else '',
            'unit': item.unit if item else '',
            'cost_price': item.cost_price if item else '',
            'city': item.city if item else '',
            'prep_date': item.prep_date.strftime('%Y-%m-%d') if item else '',
            'expiry_date': item.expiry_date.strftime('%Y-%m-%d') if item else '',
            'status': pr.status,
            'pickup_location': pr.pickup_location,
            'timestamp': pr.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        })

    return render_template('bachelorpastpurchases.html', purchases=data)


@app.route('/adminfoodsalerecords')
def adminfoodsalerecords():
    from sqlalchemy.sql import func

    # Only include accepted requests where pickup_location is not null or empty, and order by latest first
    sales = db.session.query(
        BachelorSaleItem,
        User.name.label('buyer_name'),
        User.email.label('buyer_email'),
        PurchaseRequest.pickup_location,
        PurchaseRequest.timestamp
    ).join(
        PurchaseRequest, PurchaseRequest.item_id == BachelorSaleItem.id
    ).join(
        User, PurchaseRequest.user_id == User.id
    ).filter(
        PurchaseRequest.status == 'accepted',
        PurchaseRequest.pickup_location.isnot(None),
        PurchaseRequest.pickup_location != ''
    ).order_by(PurchaseRequest.timestamp.desc()).all()  # <-- Ordering by latest

    # Calculate total sales only for records with pickup location filled
    total_sales = db.session.query(func.sum(BachelorSaleItem.cost_price)).join(
        PurchaseRequest, PurchaseRequest.item_id == BachelorSaleItem.id
    ).filter(
        PurchaseRequest.status == 'accepted',
        PurchaseRequest.pickup_location.isnot(None),
        PurchaseRequest.pickup_location != ''
    ).scalar() or 0.0

    return render_template('adminfoodsalerecords.html', sales=sales, total_sales=total_sales)

@app.route('/addevent', methods=['GET', 'POST'])
def addevent():
    if request.method == 'POST':
        try:
            title = request.form['title']
            type_ = request.form['type']
            otherType = request.form.get('otherType', None)
            description = request.form['description']
            date_str = request.form['date']
            time_str = request.form['time']
            duration = request.form.get('duration', None)
            customDuration = request.form.get('customDuration', None)
            location = request.form['location']
            volunteers = int(request.form['volunteers'])
            eligibility = request.form.get('eligibility', None)
            contact = request.form['contact']
            notes = request.form.get('notes', None)

            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            time = datetime.strptime(time_str, '%H:%M').time()

            new_event = Event(
                title=title,
                type=type_,
                otherType=otherType if otherType else None,
                description=description,
                date=date,
                time=time,
                duration=duration if duration else None,
                customDuration=customDuration if customDuration else None,
                location=location,
                volunteers=volunteers,
                eligibility=eligibility if eligibility else None,
                contact=contact,
                notes=notes if notes else None
            )

            db.session.add(new_event)
            db.session.commit()

            flash('Event created successfully!', 'success')
            return redirect(url_for('addevent'))
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
            return redirect(url_for('addevent'))

    return render_template('addevent.html')

@app.route('/volunteerregisterevent')
def volunteerregisterevent():
    if 'user_id' not in session:
        flash("Please log in to view available events.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)

    if not user or user.role != 'volunteer':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    events = Event.query.all()

    # Fetch all responses of current user
    user_responses = VolunteerEventResponse.query.filter_by(user_id=user.id).all()
    response_map = {r.event_id: r.response for r in user_responses}

    # Create a dictionary mapping event_id to registered count
    registered_counts = {}
    event_status_map = {}  # event_id -> True (expired) or False (upcoming)
    for event in events:
        event_datetime = datetime.combine(event.date, event.time)
        is_expired = datetime.now() > event_datetime
        event_status_map[event.id] = is_expired
        count = VolunteerEventResponse.query.filter_by(event_id=event.id, response='registered').count()
        registered_counts[event.id] = count

    # Sort events based on criteria:
    def event_sort_key(event):
        response = response_map.get(event.id, None)
        is_full = registered_counts[event.id] >= event.volunteers
        is_expired = datetime.now() > datetime.combine(event.date, event.time)
        is_closed = is_full or is_expired
    
        if response is None and not is_closed:
            return (0, event.id)  # No response, still available
        elif response == 'registered':
            return (1, event.id)  # Registered
        elif response == 'not_interested':
            return (2, event.id)  # Not Interested
        elif is_closed:
            return (3, event.id)  # Registrations Closed
        else:
            return (4, event.id)  # Fallback

    sorted_events = sorted(events, key=event_sort_key)

    return render_template(
        'volunteerregisterevent.html',
        events=sorted_events,
        response_map=response_map,
        registered_counts=registered_counts,
        event_status_map=event_status_map
    )



@app.route('/volunteer/register_event/<int:event_id>', methods=['POST'])
def register_event(event_id):
    if 'user_id' not in session:
        flash("Please log in to register for events.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)

    if not user or user.role != 'volunteer':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    event = Event.query.get_or_404(event_id)

    existing_response = VolunteerEventResponse.query.filter_by(user_id=user.id, event_id=event_id).first()
    if existing_response:
        flash('You have already responded to this event.')
        return redirect(url_for('volunteerregisterevent'))

    registered_count = VolunteerEventResponse.query.filter_by(event_id=event.id, response='registered').count()

    if registered_count < event.volunteers:
        new_response = VolunteerEventResponse(user_id=user.id, event_id=event_id, response='registered')
        db.session.add(new_response)
        db.session.commit()
        flash('You have successfully registered for the event!')
    else:
        flash('Registrations are already full for this event.')

    return redirect(url_for('volunteerregisterevent'))



@app.route('/volunteer/not_interested_event/<int:event_id>', methods=['POST'])
def not_interested_event(event_id):
    if 'user_id' not in session:
        flash("Please log in to update your event response.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)
    if not user or user.role != 'volunteer':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    existing_response = VolunteerEventResponse.query.filter_by(user_id=user.id, event_id=event_id).first()
    if existing_response:
        flash('You have already responded to this event.')
        return redirect(url_for('volunteerregisterevent'))

    response = VolunteerEventResponse(user_id=user.id, event_id=event_id, response='not_interested')
    db.session.add(response)
    db.session.commit()
    flash('You have marked yourself as not interested in this event.')
    return redirect(url_for('volunteerregisterevent'))


@app.route('/volunteerpastevents')
def volunteerpastevents():
    if 'user_id' not in session:
        flash("Please log in to view your upcoming events.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)

    if not user or user.role != 'volunteer':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    now = datetime.now()

    # Use hybrid_property or filter using Python after querying if combining date and time is complex in DB
    responses = (
        db.session.query(VolunteerEventResponse)
        .join(Event)
        .filter(
            VolunteerEventResponse.user_id == user_id,
            VolunteerEventResponse.response == 'registered'
        )
        .all()
    )

    upcoming_registered_events = []
    for response in responses:
        event = response.event
        # Combine event.date and event.time into a single datetime
        event_datetime = datetime.combine(event.date, event.time)
        if event_datetime < now:
            upcoming_registered_events.append(event)

    # Sort upcoming events by date and time
    upcoming_registered_events.sort(key=lambda e: (e.date, e.time))

    return render_template('volunteerpastevents.html', upcoming_events=upcoming_registered_events)



@app.route('/volunteerupcomingevents')
def volunteerupcomingevents():
    if 'user_id' not in session:
        flash("Please log in to view your upcoming events.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user = User.query.get(user_id)

    if not user or user.role != 'volunteer':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('login'))

    now = datetime.now()

    # Use hybrid_property or filter using Python after querying if combining date and time is complex in DB
    responses = (
        db.session.query(VolunteerEventResponse)
        .join(Event)
        .filter(
            VolunteerEventResponse.user_id == user_id,
            VolunteerEventResponse.response == 'registered'
        )
        .all()
    )

    upcoming_registered_events = []
    for response in responses:
        event = response.event
        # Combine event.date and event.time into a single datetime
        event_datetime = datetime.combine(event.date, event.time)
        if event_datetime >= now:
            upcoming_registered_events.append(event)

    # Sort upcoming events by date and time
    upcoming_registered_events.sort(key=lambda e: (e.date, e.time))

    return render_template('volunteerupcomingevents.html', upcoming_events=upcoming_registered_events)


@app.route('/adminallevents')
def adminallevents():
    # Order by creation time if exists, else by ID descending for latest created first
    events = Event.query.order_by(Event.id.desc()).all()  # or Event.created_at.desc()

    event_data = []

    for event in events:
        # Get all responses for this event
        responses = VolunteerEventResponse.query.filter_by(event_id=event.id).all()
        
        # Map user_id -> response
        user_responses = {r.user_id: r.response for r in responses}
        
        # Get only users with role 'volunteer'
        volunteers = User.query.filter_by(role='volunteer').all()

        # Group volunteers by their response
        registered_users = [u for u in volunteers if user_responses.get(u.id) == 'registered']
        not_interested_users = [u for u in volunteers if user_responses.get(u.id) == 'not_interested']
        not_responded_users = [u for u in volunteers if u.id not in user_responses]

        event_data.append({
            'event': event,
            'registered_users': registered_users,
            'not_interested_users': not_interested_users,
            'not_responded_users': not_responded_users,
        })

    return render_template('adminallevents.html', event_data=event_data)

from flask import request, jsonify, session, redirect, url_for, render_template
from sqlalchemy import or_, and_
from datetime import datetime
from pytz import timezone

@app.route('/volunteerchat')
def volunteerchat():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = User.query.get(user_id)
    if not user:
        return "User not found", 404

    if user.role not in ['volunteer', 'admin']:
        return "Access denied", 403

    return render_template('volunteerchat.html', username=user.name, sender_type=user.role)

from pytz import utc

# Send message route
@app.route('/send_message', methods=['POST'])
def send_message():
    try:
        data = request.json
        user_id = session.get('user_id')

        if not user_id:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        message = data.get('message')
        receiver = data.get('receiver') if data.get('option') == 'specific' else None
        option = data.get('option')

        if not message:
            return jsonify({'success': False, 'error': 'Empty message'}), 400

        new_msg = ChatMessage(
        sender=user.email,
        receiver=receiver,
        message=message,
        option=option,
        sent_at=datetime.utcnow().replace(tzinfo=utc),
        sender_id=user.id,
        sender_name=user.name,
        sender_type=user.role,
        is_read=False  # NEW: default unread
        )

        db.session.add(new_msg)
        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        print("Send Error:", str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


# Get message route
from datetime import timedelta

@app.route('/get_messages')
def get_messages():
    try:
        user_id = session.get('user_id')
        user = User.query.get(user_id)
        if not user:
            return jsonify([])

        option = request.args.get('option')
        receiver = request.args.get('receiver')
        messages = []

        if option == "all":
            messages = ChatMessage.query.filter_by(option="all").order_by(ChatMessage.sent_at.asc()).all()

        elif option == "volunteers":
            if user.role == 'admin':
                return jsonify([])
            else:
                messages = ChatMessage.query.filter_by(option="volunteers").order_by(ChatMessage.sent_at.asc()).all()

        elif option == "specific" and receiver:
            messages = ChatMessage.query.filter(
                or_(
                    and_(ChatMessage.sender == user.email, ChatMessage.receiver == receiver),
                    and_(ChatMessage.sender == receiver, ChatMessage.receiver == user.email)
                )
            ).order_by(ChatMessage.sent_at.asc()).all()
        
        result = [{
            'sender': msg.sender_name,
            'message': msg.message,
            'time': (msg.sent_at + timedelta(hours=5, minutes=30)).strftime('%b %d, %Y at %I:%M %p')
        } for msg in messages]

        return jsonify(result)

    except Exception as e:
        print("Fetch Error:", str(e))
        return jsonify([])



# Needed for dropdown to load all users in volunteerchat.html
@app.route('/get_receivers')
def get_receivers():

    try:
        users = User.query.filter(User.role.in_(['volunteer', 'admin'])).all()
        return jsonify([{'email': u.email, 'name': u.name, 'role': u.role} for u in users])
    except Exception as e:
        print("User Fetch Error:", str(e))
        return jsonify([])

@app.route('/get_unread_notifications')
def get_unread_notifications():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify([])

    user = User.query.get(user_id)
    if not user:
        return jsonify([])

    notifications = []

    # SPECIFIC PERSON NOTIFICATIONS
    specific_msgs = ChatMessage.query.filter_by(
        receiver=user.email,
        is_read=False,
        option='specific'
    ).all()

    specific_senders = {}
    for msg in specific_msgs:
        if msg.sender_name not in specific_senders:
            specific_senders[msg.sender_name] = 0
        specific_senders[msg.sender_name] += 1

    for sender, count in specific_senders.items():
        notifications.append({'sender': sender, 'type': 'specific', 'count': count})

    # ALL GROUP NOTIFICATIONS
    all_msgs = ChatMessage.query.filter_by(
        option='all',
        is_read=False,
        receiver=None  # group messages won't have a receiver
    ).all()

    if any(msg.sender != user.email for msg in all_msgs):
        notifications.append({'sender': 'All Group', 'type': 'all', 'count': 1})

    # VOLUNTEER GROUP NOTIFICATIONS
    if user.role != 'admin':  # only volunteers should see these
        vol_msgs = ChatMessage.query.filter_by(
            option='volunteers',
            is_read=False,
            receiver=None
        ).all()

        if any(msg.sender != user.email for msg in vol_msgs):
            notifications.append({'sender': 'Volunteers Group', 'type': 'volunteers', 'count': 1})

    return jsonify(notifications)

@app.route('/mark_messages_as_read', methods=['POST'])
def mark_messages_as_read():
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        data = request.get_json()
        option = data.get('option')
        receiver_email = data.get('receiver')

        if option == 'specific' and receiver_email:
            # Mark specific messages as read for this user
            messages = ChatMessage.query.filter(
                ChatMessage.option == 'specific',
                ChatMessage.sender == receiver_email,
                ChatMessage.receiver == user.email,
                ChatMessage.is_read == False
            ).all()

        elif option == 'all':
            messages = ChatMessage.query.filter(
                ChatMessage.option == 'all',
                ChatMessage.receiver == None,
                ChatMessage.is_read == False
            ).all()

        elif option == 'volunteers':
            messages = ChatMessage.query.filter(
                ChatMessage.option == 'volunteers',
                ChatMessage.receiver == None,
                ChatMessage.is_read == False
            ).all()
        else:
            return jsonify({'success': False, 'error': 'Invalid option'}), 400

        for msg in messages:
            # Don't mark messages you sent yourself as read
            if msg.sender != user.email:
                msg.is_read = True

        db.session.commit()
        return jsonify({'success': True})

    except Exception as e:
        print("Mark Read Error:", str(e))
        return jsonify({'success': False, 'error': str(e)}), 500



@app.route('/adminvolunteerchat')
def adminvolunteerchat():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = User.query.get(user_id)
    if not user:
        return "User not found", 404

    if user.role not in ['volunteer', 'admin']:
        return "Access denied", 403

    return render_template('adminvolunteerchat.html', username=user.name, sender_type=user.role)

@app.route('/adminfoodwaste')
def adminfoodwaste():
    return render_template('adminfoodwaste.html')

@app.route('/volunteeranimaldonation')
def volunteeranimaldonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('volunteeranimaldonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

@app.route('/adminanimaldonation')
def adminanimaldonation():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return render_template('adminanimaldonation.html', full_name=user.name, email=user.email)
    # If not logged in or user not found, redirect to login or show empty
    return redirect(url_for('login'))

from flask import session, redirect, url_for

@app.route("/admindefault")
def admindefault():
    from sqlalchemy import func
    today = date.today()

    user_id = session.get('user_id')  # Get user from session
    if not user_id:
        return redirect(url_for('login'))  # Redirect if not logged in

    admin_user = User.query.get(user_id)

    # Donations per day chart
    donation_stats = (
        db.session.query(
            func.date(FoodDonation.created_at),
            func.count()
        )
        .group_by(func.date(FoodDonation.created_at))
        .order_by(func.date(FoodDonation.created_at))
        .all()
    )

    donation_dates = [str(date) for date, _ in donation_stats]
    donation_counts = [count for _, count in donation_stats]

    # Clean food category distribution: Human vs Animal only
    human_targets = ['human', 'volunteer', 'bachelor', 'admin']
    animal_targets = ['animal', 'volunteer-animal', 'admin-animal']

    human_count = db.session.query(func.count()).filter(FoodDonation.donation_target.in_(human_targets)).scalar()
    animal_count = db.session.query(func.count()).filter(FoodDonation.donation_target.in_(animal_targets)).scalar()

    category_distribution = [human_count, animal_count]  # [Human, Animal]

    recent_donations_raw = FoodDonation.query.order_by(FoodDonation.created_at.desc()).limit(5).all()
    recent_donations = [
        {
            "donor_name": d.full_name,
            "quantity": d.quantity,
            "unit": d.unit,
            "donation_target": d.donation_target,
            "created_at": d.created_at
        }
        for d in recent_donations_raw
    ]

    recent_alerts = EmergencyAlert.query.order_by(EmergencyAlert.created_at.desc()).limit(5).all()

    return render_template(
        "admindefault.html",
        admin_name=admin_user.name if admin_user else "Admin",
        donation_dates=donation_dates,
        donation_counts=donation_counts,
        category_distribution=category_distribution,
        total_donations = db.session.query(FoodDonation).count(),
        bachelor_approvals=PurchaseRequest.query.filter_by(status='pending').count(),
        emergency_alerts=EmergencyAlert.query.count(),
        upcoming_events=Event.query.filter(Event.date >= today).count(),
        recent_donations=recent_donations,
        recent_alerts=recent_alerts
    )

import requests
API_KEY = '#your nutrients API key'

@app.route('/nutrition', methods=['GET', 'POST'])
def nutrition():
    error = None
    mode = None
    normal_result = None
    meal_plan = None
    grocery_search_results = []
    donation_target = "neutral"  # default

    # Check session and user on GET and POST
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])

    if not user:
        return redirect(url_for('login'))

    if user.donor_type in ["human", "animal"]:
        donation_target = user.donor_type
    elif user.role in ["admin", "volunteer", "bachelor"]:
        donation_target = user.role

    if request.method == 'POST':
        mode = request.form.get('mode')

        if mode == 'normal':
            ingredients = request.form.get('ingredients')
            url = 'https://api.spoonacular.com/recipes/parseIngredients'
            params = {
                'apiKey': API_KEY,
                'includeNutrition': True
            }
            data = {
                'ingredientList': ingredients,
                'servings': 1
            }
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            try:
                response = requests.post(url, params=params, headers=headers, data=data)
                if response.status_code == 200:
                    normal_result = response.json()
                else:
                    error = f"Error {response.status_code}: {response.text}"
            except Exception as e:
                error = str(e)

        elif mode == 'meal_planner':
            calories = request.form.get('calories', 2000)
            diet = request.form.get('diet', '')
            url = 'https://api.spoonacular.com/mealplanner/generate'
            params = {
                'timeFrame': 'day',
                'targetCalories': calories,
                'diet': diet,
                'apiKey': API_KEY
            }
            try:
                res = requests.get(url, params=params).json()
                meal_plan = res.get('meals', [])
            except Exception as e:
                error = str(e)

        elif mode == 'grocery_search':
            query = request.form.get('product_query')
            url = 'https://api.spoonacular.com/food/products/search'
            params = {
                'query': query,
                'number': 10,
                'apiKey': API_KEY
            }
            try:
                res = requests.get(url, params=params).json()
                grocery_search_results = res.get("products", [])

                # Fetch detailed nutrition info for each product
                for product in grocery_search_results:
                    try:
                        product_id = product.get('id')
                        if product_id:
                            detail_url = f"https://api.spoonacular.com/food/products/{product_id}"
                            detail_res = requests.get(detail_url, params={'apiKey': API_KEY})
                            detail_json = detail_res.json()
                            if 'nutrition' in detail_json:
                                product['nutrition'] = detail_json['nutrition']
                    except Exception as e:
                        print(f"Error fetching details for product ID {product_id}: {e}")

            except Exception as e:
                error = str(e)

    return render_template(
        'nutrition.html',
        error=error,
        mode=mode,
        normal_result=normal_result,
        meal_plan=meal_plan,
        grocery_search_results=grocery_search_results,
        donation_target=donation_target
    )


# from flask_cors import CORS
import google.generativeai as genai
# CORS(app)
# Configure Gemini API
genai.configure(api_key="#your gemini API key")  # Keep this secret in production

# Create the model
model = genai.GenerativeModel("models/gemini-2.5-flash")
@app.route("/recipegenerator", methods=["GET", "POST"])
def recipegenerator():
    if request.method == "GET":
        if 'user_id' not in session:
            return redirect(url_for('login'))

        user = User.query.get(session['user_id'])

        if not user:
            return redirect(url_for('login'))

        if user.donor_type in ["human", "animal"]:
            donation_target = user.donor_type
        elif user.role in ["admin", "volunteer", "bachelor"]:
            donation_target = user.role
        else:
            donation_target = "neutral"

        return render_template("recipegenerator.html", donation_target=donation_target)

    else:
        user_input = request.json.get("message")
        if not user_input:
            return jsonify(reply="Please send a message."), 400

        try:
            response = model.generate_content(user_input)
            return jsonify(reply=response.text)
        except Exception as e:
            print("Error:", e)
            return jsonify(reply="Sorry, I couldn't process that. Please try again."), 500

from werkzeug.utils import secure_filename
import os
from datetime import datetime, timezone
import pytz
from pytz import timezone as pytz_timezone  # <- rename here


app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/admingallery', methods=['GET', 'POST'])
def admingallery():
    if request.method == 'POST':
        user_id = request.form['user_id']
        photo = request.files['photo']

        if photo and user_id:
            filename = secure_filename(photo.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            photo.save(filepath)

            new_photo = UserPhoto(filename=filename, user_id=user_id)
            db.session.add(new_photo)
            db.session.commit()
            flash('Photo uploaded successfully and assigned to user!', 'success')
            return redirect('/admingallery')

    users = User.query.all()
    return render_template('admingallery.html', users=users)

@app.route('/impactgallery')
def impactgallery():
    user_id = session.get('user_id')
    if not user_id:
        return redirect('/login')

    user = User.query.get(user_id)
    if not user:
        return redirect('/login')

    photos = UserPhoto.query.filter_by(user_id=user_id).order_by(UserPhoto.upload_time.desc()).all()

    # Determine theme
    if user.donor_type in ["human", "animal"]:
        donation_target = user.donor_type
    elif user.role in ["volunteer", "bachelor"]:
        donation_target = user.role
    else:
        donation_target = "neutral"

    return render_template('impactgallery.html', photos=photos, donation_target=donation_target)


india = pytz_timezone('Asia/Kolkata')
@app.template_filter('format_localtime')
def format_localtime(utc_dt):
    if not utc_dt:
        return ''
    if utc_dt.tzinfo is None:
        utc_dt = utc_dt.replace(tzinfo=pytz.UTC)
    india_time = utc_dt.astimezone(india)
    return india_time.strftime('%d-%m-%Y %I:%M:%S %p')

from datetime import datetime
@app.route("/contactsubmission")
def contactsubmission():
    # Fetch all contact form records (latest first)
    submissions = ContactForm.query.order_by(ContactForm.submitted_at.desc()).all()
    return render_template("contactsubmission.html", submissions=submissions)

@app.route("/api/food-deficiency")
def food_deficiency_points():
    user_role = session.get('user_role')
    donor_type = None
    if user_role == 'donor':
        donor_type = User.query.get(session['user_id']).donor_type

    human_data = [
        {"lat": 17.3850, "lng": 78.4867, "weight": 3.0, "area": "Hyderabad"},
        {"lat": 17.4300, "lng": 78.5000, "weight": 2.5, "area": "Hyderabad North"},
        {"lat": 17.3100, "lng": 78.5500, "weight": 2.0, "area": "Hyderabad South"},
        {"lat": 17.4500, "lng": 78.4800, "weight": 2.8, "area": "Secunderabad"},
        {"lat": 17.3700, "lng": 78.4900, "weight": 2.2, "area": "Old City"}
    ]

    animal_data = [
        {"lat": 17.4000, "lng": 78.4900, "weight": 2.5, "area": "Animal Shelter A"},
        {"lat": 17.4200, "lng": 78.5100, "weight": 3.2, "area": "Animal Shelter B"},
        {"lat": 17.3600, "lng": 78.4700, "weight": 2.0, "area": "Outskirts East"},
        {"lat": 17.3400, "lng": 78.5300, "weight": 1.8, "area": "Outskirts West"},
        {"lat": 17.4600, "lng": 78.5200, "weight": 2.7, "area": "Forest Area"}
    ]

    # Logic based on role
    if user_role == "donor":
        if donor_type == "human":
            return jsonify({"humans": human_data, "animals": []})
        elif donor_type == "animal":
            return jsonify({"humans": [], "animals": animal_data})
    elif user_role in ["volunteer", "admin"]:
        return jsonify({"humans": human_data, "animals": animal_data})
    else:
        # default: return empty if no role matches
        return jsonify({"humans": [], "animals": []})


@app.route("/heatmap")
def heatmap():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    if not user:
        return redirect(url_for('login'))
    # Determine theme based on the first donation target, default 'human'
    # Determine theme based on first donation's target, or fallback to user role
    if user.donor_type in ["human", "animal"]:
        donation_target = user.donor_type
    elif user.role in ["admin", "volunteer"]:
        donation_target = user.role
    else:
        donation_target = "neutral"  # fallback if role/donor_type is missing
    return render_template("heatmap.html",donation_target=donation_target)

if __name__ == '__main__':
    app.run(debug=True)
