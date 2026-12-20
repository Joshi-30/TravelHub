from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import date
import os
import uuid
import boto3
from botocore.exceptions import ClientError

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-demo-only-change-before-hosting")
region = os.environ.get("AWS_REGION", "ap-south-1")
users_name = os.environ.get("TRAVELHUB_USERS_TABLE", "TravelHubUsers")
bookings_name = os.environ.get("TRAVELHUB_BOOKINGS_TABLE", "TravelHubBookings")
topic_arn = os.environ.get("TRAVELHUB_SNS_TOPIC_ARN", "")
booking_key = os.environ.get("TRAVELHUB_BOOKING_KEY", "ID")

def table(name):
    return boto3.resource("dynamodb", region_name=region).Table(name)

DESTINATIONS = [
    {"id":"bali","name":"Bali, Indonesia","country":"Indonesia","style":"Island escape","days":6,"price":899,"rating":"4.9","image":"https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=1200&q=85","description":"Slow mornings, emerald rice terraces, and warm island evenings."},
    {"id":"kyoto","name":"Kyoto, Japan","country":"Japan","style":"Culture & temples","days":5,"price":1240,"rating":"4.8","image":"https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1200&q=85","description":"Lantern-lit lanes, quiet gardens, and centuries of stories."},
    {"id":"amalfi","name":"Amalfi Coast, Italy","country":"Italy","style":"Coastal escape","days":7,"price":1580,"rating":"4.9","image":"https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=1200&q=85","description":"Sun-washed villages, sparkling water, and long lunches."},
    {"id":"ladakh","name":"Ladakh, India","country":"India","style":"Mountain adventure","days":7,"price":420,"rating":"4.9","image":"https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1200&q=85","description":"High passes, wide skies, and Himalayan trails."},
    {"id":"marrakech","name":"Marrakech, Morocco","country":"Morocco","style":"City & culture","days":4,"price":760,"rating":"4.7","image":"https://images.unsplash.com/photo-1539020140153-e479b8c22e70?auto=format&fit=crop&w=1200&q=85","description":"Colorful souks, courtyard riads, and evening markets."},
    {"id":"iceland","name":"South Coast, Iceland","country":"Iceland","style":"Nature & adventure","days":6,"price":1890,"rating":"4.9","image":"https://images.unsplash.com/photo-1476610182048-b716b8518aae?auto=format&fit=crop&w=1200&q=85","description":"Waterfalls, black-sand beaches, and otherworldly landscapes."},
]

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.context_processor
def common():
    return {"today": date.today().isoformat()}

@app.get("/")
def index():
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "All")
    trips = [d for d in DESTINATIONS if (not q or q in (d["name"]+" "+d["country"]+" "+d["style"]).lower()) and (category == "All" or category.lower() in d["style"].lower())]
    return render_template("index.html", destinations=trips, query=q, category=category)

@app.get("/destination/<destination_id>")
def destination(destination_id):
    d = next((x for x in DESTINATIONS if x["id"] == destination_id), None)
    if not d:
        return render_template("404.html"), 404
    return render_template("destination.html", destination=d)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or "@" not in email or len(password) < 8:
            flash("Enter your name, email and a password of at least 8 characters.", "error")
        else:
            try:
                table(users_name).put_item(Item={"email":email,"name":name,"password_hash":generate_password_hash(password)}, ConditionExpression="attribute_not_exists(email)")
            except ClientError as e:
                if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                    flash("An account with that email already exists.", "error")
                else:
                    raise
            else:
                session.update(user_id=email, user_name=name)
                return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = table(users_name).get_item(Key={"email":email}).get("Item")
        if user and check_password_hash(user["password_hash"], password):
            session.update(user_id=email, user_name=user["name"])
            return redirect(url_for("index"))
        flash("Email or password was not recognized.", "error")
    return render_template("login.html")

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/book/<destination_id>", methods=["GET", "POST"])
@login_required
def book(destination_id):
    d = next((x for x in DESTINATIONS if x["id"] == destination_id), None)
    if not d:
        return render_template("404.html"), 404
    if request.method == "POST":
        guest = request.form.get("guest", "").strip()
        email = request.form.get("email", "").strip()
        travel_date = request.form.get("travel_date", "")
        try:
            guests = int(request.form.get("guests", "1"))
            departure = date.fromisoformat(travel_date)
            if not guest or "@" not in email or departure < date.today() or not 1 <= guests <= 12:
                raise ValueError()
        except ValueError:
            flash("Check your details, date and traveller count.", "error")
            return render_template("booking.html", destination=d)
        booking_id = "TH-" + uuid.uuid4().hex[:8].upper()
        item = {booking_key:booking_id, "user_id":session["user_id"], "destination_id":d["id"], "destination":d["name"], "guest_name":guest, "email":email, "travel_date":travel_date, "guests":guests, "total":d["price"]*guests, "status":"Confirmed"}
        table(bookings_name).put_item(Item=item, ConditionExpression="attribute_not_exists(#key)", ExpressionAttributeNames={"#key":booking_key})
        if topic_arn:
            try:
                boto3.client("sns", region_name=region).publish(TopicArn=topic_arn, Message=f"TravelHub booking {booking_id}: {d['name']}, {travel_date}, {guests} traveller(s).")
            except ClientError:
                app.logger.exception("Booking saved, but SNS notification failed")
        return redirect(url_for("confirmation", booking_id=booking_id))
    return render_template("booking.html", destination=d)

@app.get("/confirmation/<booking_id>")
@login_required
def confirmation(booking_id):
    item = table(bookings_name).get_item(Key={booking_key:booking_id}).get("Item")
    if not item or item["user_id"] != session["user_id"]:
        return render_template("404.html"), 404
    item["id"] = item[booking_key]
    return render_template("confirmation.html", booking=item)

@app.get("/my-trips")
@login_required
def my_trips():
    t = table(bookings_name)
    args = {"FilterExpression": "user_id = :uid", "ExpressionAttributeValues": {":uid": session["user_id"]}}
    bookings = []
    while True:
        response = t.scan(**args)
        bookings.extend(response.get("Items", []))
        if "LastEvaluatedKey" not in response:
            break
        args["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    for item in bookings:
        item["id"] = item[booking_key]
    return render_template("my_trips.html", bookings=bookings)

@app.get("/health")
def health():
    return {"status":"ok"}

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)

