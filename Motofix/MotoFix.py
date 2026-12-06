
from flask import Flask, render_template, request, redirect, url_for, flash, session
from config import Config
from models import db, User, Appointment
from datetime import datetime, date
from functools import wraps



# ==========================================
# ADMIN ACCESS CONTROL
# ==========================================




def admin_required(route_function):
    @wraps(route_function)
    def decorated_function(*args, **kwargs):

        # Check if user is logged in
        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))

        # Retrieve current user
        user = db.session.get(User, session["user_id"])

        # Check administrator permissions
        if not user or not user.is_admin:
            flash("You do not have permission to access this page.", "error")
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return decorated_function


app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Connect database
db.init_app(app)


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/admin")
@admin_required
def admin_dashboard():

    # Get appointment statistics
    total_appointments = Appointment.query.count()

    pending_appointments = Appointment.query.filter_by(
        status="Pending"
    ).count()

    confirmed_appointments = Appointment.query.filter_by(
        status="Confirmed"
    ).count()

    completed_appointments = Appointment.query.filter_by(
        status="Completed"
    ).count()

    # Get total registered customers
    total_customers = User.query.filter_by(
        is_admin=False
    ).count()

    # Retrieve recent appointments
    recent_appointments = Appointment.query.order_by(
        Appointment.created_at.desc()
    ).limit(10).all()

    return render_template(
        "admin/dashboard.html",
        total_appointments=total_appointments,
        pending_appointments=pending_appointments,
        confirmed_appointments=confirmed_appointments,
        completed_appointments=completed_appointments,
        total_customers=total_customers,
        recent_appointments=recent_appointments
    )


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Check whether fields were entered
        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("login.html")

        # Find the registered user
        user = User.query.filter_by(email=email).first()

        # Verify account and password
        if user and user.check_password(password):

            # Clear any previous session data
            session.clear()

            # Save the logged-in user's information
            session["user_id"] = user.id
            session["username"] = user.full_name
            session["is_admin"] = user.is_admin

            flash("Login successful!", "success")

            return redirect(url_for("home"))

        else:
            flash("Invalid email or password.", "error")

    return render_template("login.html")


@app.route("/admin/appointments/<int:appointment_id>/status", methods=["POST"])
@admin_required
def update_appointment_status(appointment_id):

    # Find the appointment in the database
    appointment = Appointment.query.get_or_404(appointment_id)

    # Get the new status from the form
    new_status = request.form.get("status")

    # Only allow these statuses
    allowed_statuses = ["Pending", "Confirmed", "Completed", "Cancelled"]

    if new_status not in allowed_statuses:
        flash("Invalid appointment status.", "error")
        return redirect(url_for("admin_dashboard"))

    # Update the appointment
    appointment.status = new_status

    try:
        db.session.commit()
        flash("Appointment status updated successfully!", "success")

    except Exception:
        db.session.rollback()
        app.logger.exception("Appointment status update failed")
        flash("Unable to update appointment status.", "error")

    return redirect(url_for("admin_dashboard"))


@app.route("/appointment", methods=["GET", "POST"])
def appointment():

    # Require the customer to be logged in
    if "user_id" not in session:
        flash("Please log in to book an appointment.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":

        service = request.form.get("service")
        vehicle = request.form.get("vehicle", "").strip()
        appointment_date = request.form.get("appointment_date")
        appointment_time = request.form.get("appointment_time")
        notes = request.form.get("notes", "").strip()

        # Validate required fields
        if not all([service, vehicle, appointment_date, appointment_time]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("appointment"))

        try:
            selected_date = datetime.strptime(
                appointment_date, "%Y-%m-%d"
            ).date()

            selected_time = datetime.strptime(
                appointment_time, "%H:%M"
            ).time()

            if selected_date < date.today():
                flash("Please select a future date.", "error")
                return redirect(url_for("appointment"))

            new_appointment = Appointment(
                user_id=session["user_id"],
                service=service,
                vehicle=vehicle,
                appointment_date=selected_date,
                appointment_time=selected_time,
                notes=notes
            )

            db.session.add(new_appointment)
            db.session.commit()

            flash("Your appointment has been booked!", "success")
            return redirect(url_for("appointment_success"))

        except ValueError:
            flash("Invalid appointment date or time.", "error")
        except Exception:
            db.session.rollback()
            app.logger.exception("Appointment booking failed")
            flash("Unable to book appointment. Please try again.", "error")

    return render_template("appointment.html")


@app.route("/appointment-success")
def appointment_success():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("appointment_success.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        # Get information from registration form
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validate fields
        if not all([full_name, email, phone, password, confirm_password]):
            flash('Please fill in all fields.', 'error')
            return render_template('register.html')

        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        # Check if email already exists
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash('An account with this email already exists.', 'error')
            return render_template('register.html')

        # Create new user
        new_user = User(
            full_name=full_name,
            email=email,
            phone=phone
        )

        # Hash password
        new_user.set_password(password)

        # Save user to PostgreSQL
        try:
            db.session.add(new_user)
            db.session.commit()

            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))

        except Exception:
            db.session.rollback()
            app.logger.exception("Registration failed")
            flash('Unable to create account. Please try again.', 'error')

    return render_template('register.html')

@app.route("/my-appointments")
def my_appointments():

    # Require the customer to be logged in
    if "user_id" not in session:
        flash("Please log in to view your appointments.", "error")
        return redirect(url_for("login"))

    # Retrieve this customer's appointments from PostgreSQL
    appointments = Appointment.query.filter_by(
        user_id=session["user_id"]
    ).order_by(
        Appointment.appointment_date.desc(),
        Appointment.appointment_time.desc()
    ).all()

    return render_template(
        "my_appointments.html",
        appointments=appointments
    )

with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
