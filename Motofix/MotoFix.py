
from flask import Flask, render_template, request, redirect, url_for, flash, session
from config import Config
from models import db, User


app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Connect database
db.init_app(app)


@app.route("/")
def home():
    return render_template("index.html")



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.full_name or user.username

            flash("Login successful!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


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




if __name__ == "__main__":
    app.run(debug=True)
