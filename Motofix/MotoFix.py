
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


<<<<<<< HEAD
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.username

            flash("Login successful!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))
=======
@app.route('/register', methods=['GET', 'POST'])
def register():
    return render_template('register.html')

>>>>>>> 7a6e778 (register)


if __name__ == "__main__":
    app.run(debug=True)
