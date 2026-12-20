# TravelHub AWS edition

Flask website with DynamoDB user and booking storage and SNS booking announcements.
The HTML templates contain their own CSS. Destinations are sample data in app.py.

## AWS resources

Use the same AWS region for both tables and the SNS topic.

| Resource | Name | Partition key |
| --- | --- | --- |
| DynamoDB users | TravelHubUsers | email (String) |
| DynamoDB bookings | TravelHubBookings | ID (String) |
| SNS standard topic | TravelHubNotifications | Not applicable |

The booking key defaults to uppercase ID to match the table shown in your screenshot.
If your table uses lowercase id, set TRAVELHUB_BOOKING_KEY to id.
Subscribe an email to the SNS topic and confirm the subscription to receive announcements.

## Configuration

Set AWS_REGION to your resource region, for example ap-south-1.
Set TRAVELHUB_SNS_TOPIC_ARN to the full ARN shown on the SNS topic page.
Optional settings are TRAVELHUB_USERS_TABLE, TRAVELHUB_BOOKINGS_TABLE and TRAVELHUB_BOOKING_KEY.
The application expects the AWS environment to provide access to DynamoDB and SNS.
Set FLASK_SECRET_KEY to a private random value for hosted use. The default is for local demonstration only.

## Run locally

In PowerShell, open this folder and install dependencies with

    py -m pip install -r requirements.txt

Set the region and topic ARN for this PowerShell session, replacing the example ARN
with your own topic ARN.

    $env:AWS_REGION = "ap-south-1"
    $env:TRAVELHUB_SNS_TOPIC_ARN = "YOUR_TOPIC_ARN"
    py app.py

Open http://127.0.0.1:5000. AWS access must already be available in the runtime
for registration and booking to work. The website does not use SQLite in this version.

## Hosting

Copy the project to your EC2 instance, install requirements and configure the
environment variables for the application process. On Linux, run the WSGI app with

    gunicorn --bind 127.0.0.1:8000 app:app

Use your hosting setup to serve the application at its public address.
This package does not provision or deploy AWS resources.

## Demo flow

Register, browse a destination, book a trip and open My trips. Check the users and
bookings tables and the confirmed SNS subscription. SNS announcements go to the
topic's subscribers. A notification failure is logged after the booking is saved.
My trips scans the bookings table for this small demo. A larger deployment should
use an index for per-user queries and a durable notification workflow.
