import warnings

import numpy as np
import pandas as pd
from flask import Flask, render_template, request, send_from_directory, redirect, url_for, session, flash, jsonify
from flask_mail import Message, Mail

import dot_env

warnings.filterwarnings("ignore")
from sklearn import svm
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier, VotingClassifier

import csv, os, uuid
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__, static_folder='static')
app.secret_key = ''
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours
app.config['DEBUG'] = True

feature = [
    'back_pain', 'constipation', 'abdominal_pain', 'diarrhoea', 'mild_fever', 'yellow_urine', 'yellowing_of_eyes',
    'acute_liver_failure', 'fluid_overload', 'swelling_of_stomach', 'swelled_lymph_nodes', 'malaise',
    'blurred_and_distorted_vision', 'phlegm', 'throat_irritation', 'redness_of_eyes', 'sinus_pressure', 'runny_nose',
    'congestion', 'chest_pain', 'weakness_in_limbs', 'fast_heart_rate', 'pain_during_bowel_movements',
    'pain_in_anal_region',
    'bloody_stool', 'irritation_in_anus', 'neck_pain', 'dizziness', 'cramps', 'bruising', 'obesity', 'swollen_legs',
    'swollen_blood_vessels', 'puffy_face_and_eyes', 'enlarged_thyroid', 'brittle_nails', 'swollen_extremeties',
    'excessive_hunger', 'extra_marital_contacts', 'drying_and_tingling_lips', 'slurred_speech', 'knee_pain',
    'hip_joint_pain',
    'muscle_weakness', 'stiff_neck', 'swelling_joints', 'movement_stiffness', 'spinning_movements', 'loss_of_balance',
    'unsteadiness', 'weakness_of_one_body_side', 'loss_of_smell', 'bladder_discomfort', 'foul_smell_of urine',
    'continuous_feel_of_urine', 'passage_of_gases', 'internal_itching', 'toxic_look_(typhos)', 'depression',
    'irritability',
    'muscle_pain', 'altered_sensorium', 'red_spots_over_body', 'belly_pain', 'abnormal_menstruation',
    'dischromic _patches',
    'watering_from_eyes', 'increased_appetite', 'polyuria', 'family_history', 'mucoid_sputum', 'rusty_sputum',
    'lack_of_concentration', 'visual_disturbances', 'receiving_blood_transfusion', 'receiving_unsterile_injections',
    'coma',
    'stomach_bleeding', 'distention_of_abdomen', 'history_of_alcohol_consumption', 'fluid_overload', 'blood_in_sputum',
    'prominent_veins_on_calf', 'palpitations', 'painful_walking', 'pus_filled_pimples', 'blackheads', 'scurring',
    'skin_peeling',
    'silver_like_dusting', 'small_dents_in_nails', 'inflammatory_nails', 'blister', 'red_sore_around_nose',
    'yellow_crust_ooze'
]

symptom_set = {}
for i in sorted(feature):
    j = str(i).replace("_", " ")
    symptom_set[i] = str(i).replace("_", " ").upper()

disease = [
    'Fungal infection', 'Allergy', 'GERD', 'Chronic cholestasis', 'Drug Reaction', 'Peptic ulcer diseae', 'AIDS',
    'Diabetes',
    'Gastroenteritis', 'Bronchial Asthma', 'Hypertension', 'Migraine', 'Cervical spondylosis',
    'Paralysis (brain hemorrhage)',
    'Jaundice', 'Malaria', 'Chicken pox', 'Dengue', 'Typhoid', 'hepatitis A', 'Hepatitis B', 'Hepatitis C',
    'Hepatitis D',
    'Hepatitis E', 'Alcoholic hepatitis', 'Tuberculosis', 'Common Cold', 'Pneumonia', 'Dimorphic hemmorhoids(piles)',
    'Heartattack', 'Varicoseveins', 'Hypothyroidism', 'Hyperthyroidism', 'Hypoglycemia', 'Osteoarthristis', 'Arthritis',
    '(vertigo) Paroymsal  Positional Vertigo', 'Acne', 'Urinary tract infection', 'Psoriasis', 'Impetigo'
]


def init_csv_files():
     if not os.path.exists('users.csv'):
        with open('users.csv', 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['user_id', 'username', 'email', 'password_hash', 'created_at'])
        print("Created users.csv")

     if not os.path.exists('predictions.csv'):
         with open('predictions.csv', 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(
                ['prediction_id', 'user_id', 'username', 'symptoms', 'predicted_diseases', 'top_n', 'timestamp'])
         print("Created predictions.csv")

def get_user_by_username(username):
    try:
        with open('users.csv', 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['username'].strip() == username.strip():
                    return row
    except FileNotFoundError:
        print("users.csv not found")
        return None
    except Exception as e:
        print(f"Error reading users.csv: {e}")
        return None
    return None


def get_user_by_email(email):
    try:
        with open('users.csv', 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['email'].strip() == email.strip():
                    return row
    except FileNotFoundError:
        print("users.csv not found")
        return None
    except Exception as e:
        print(f"Error reading users.csv: {e}")
        return None
    return None


def create_user(username, email, password):
    user_id = str(uuid.uuid4())
    password_hash = generate_password_hash(password)
    timestamp = datetime.now().strftime("%d/%m/%Y at %I:%M:%S %p")

    try:
        with open('users.csv', 'a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow([user_id, username.strip(), email.strip(), password_hash, timestamp])
        print(f"User created: {username} with ID: {user_id}")
        return user_id
    except Exception as e:
        print(f"Error creating user: {e}")
        return None


def email_exists(email):
    try:
        with open('users.csv', 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['email'].strip().lower() == email.strip().lower():
                    return True
    except FileNotFoundError:
        return False
    return False


list_of_user_symptoms_2 = [0] * len(feature)

Training_Data = pd.read_csv("DISEASE_TRAIN.csv")
Testing_Data = pd.read_csv("DISEASE_TEST.csv")

disease_mapping = {
    'Fungal infection': 0, 'Allergy': 1, 'GERD': 2, 'Chronic cholestasis': 3, 'Drug Reaction': 4,
    'Peptic ulcer diseae': 5, 'AIDS': 6, 'Diabetes ': 7, 'Gastroenteritis': 8, 'Bronchial Asthma': 9,
    'Hypertension ': 10, 'Migraine': 11, 'Cervical spondylosis': 12, 'Paralysis (brain hemorrhage)': 13,
    'Jaundice': 14, 'Malaria': 15, 'Chicken pox': 16, 'Dengue': 17, 'Typhoid': 18, 'hepatitis A': 19,
    'Hepatitis B': 20, 'Hepatitis C': 21, 'Hepatitis D': 22, 'Hepatitis E': 23, 'Alcoholic hepatitis': 24,
    'Tuberculosis': 25, 'Common Cold': 26, 'Pneumonia': 27, 'Dimorphic hemmorhoids(piles)': 28,
    'Heart attack': 29, 'Varicose veins': 30, 'Hypothyroidism': 31, 'Hyperthyroidism': 32,
    'Hypoglycemia': 33, 'Osteoarthristis': 34, 'Arthritis': 35, '(vertigo) Paroymsal  Positional Vertigo': 36,
    'Acne': 37, 'Urinary tract infection': 38, 'Psoriasis': 39, 'Impetigo': 40
}

for i in [Testing_Data, Training_Data]:
    i.replace({'prognosis': disease_mapping}, inplace=True)

X_train = Training_Data[feature]
y_train = Training_Data[["prognosis"]]
X_test = Testing_Data[feature]
y_test = Testing_Data[["prognosis"]]
y_train = np.ravel(y_train)

clf0 = svm.SVC(kernel='linear', probability=True)
clf1 = KNeighborsClassifier(n_neighbors=4)
clf2 = RandomForestClassifier(n_estimators=100)
clf3 = VotingClassifier(estimators=[("SVM", clf0), ("KNN", clf1), ("RandomF", clf2)], voting='soft')
clf3 = clf3.fit(X_train, y_train)

init_csv_files()



@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template(
        'index.html',
        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
        ver=APP_VERSION,
        updatedOn=UPDATED_ON,
        username=session.get('username'),
        email=get_user_by_username(session.get('username'))['email']
    )


@app.route('/prediction/new')
def index_form():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template(
        'index_form.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
        ver=APP_VERSION,
        updatedOn=UPDATED_ON,
        symptoms=symptom_set,
        username=session.get('username'),
        email=get_user_by_username(session.get('username'))['email']
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        print(f"Login attempt for username: '{username}'")

        if not username or not password:
            flash('Please enter both username and password', 'error')
            return render_template(
                'login.html',
                appanem=HTML_APP_TITLE
            )

        user = get_user_by_username(username)
        print(f"User found: {user is not None}")

        if user:
            print(f"Checking password for user: {user['username']}")
            if check_password_hash(user['password_hash'], password):
                session['user_id'] = user['user_id']
                session['username'] = user['username']
                session.permanent = True
                flash(f'Welcome back, {user["username"]}!', 'success')
                print(f"Login successful for: {username}")
                return redirect(url_for('index'))
            else:
                print("Password check failed")
                flash('Invalid password. Please try again.', 'error')
        else:
            print("User not found")
            flash('Username not found. Please check your username or register for a new account.', 'error')

    return render_template(
        'login.html',
        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        print(f"Registration attempt for: {username}, {email}")

        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template(
                'register.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )

        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'error')
            return render_template(
                'register.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template(
                'register.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template(
                'register.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )

        if '@' not in email or '.' not in email:
            flash('Please enter a valid email address', 'error')
            return render_template(
                'register.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )

        if get_user_by_username(username):
            flash('Username already exists. Please choose a different username.', 'error')
            return render_template(
                'register.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
            )

        if email_exists(email):
            flash('Email already registered. Please use a different email or login.', 'error')
            return render_template(
                'register.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
            )

        user_id = create_user(username, email, password)
        if user_id:
            session['user_id'] = user_id
            session['username'] = username
            session.permanent = True
            flash(f'Account created successfully! Welcome, {username}!', 'success')
            print(f"Registration successful for: {username}")
            return redirect(url_for('index'))
        else:
            flash('Registration failed. Please try again.', 'error')

    return render_template(
        'register.html',
        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
    )


from dot_env import EMAIL_PASSWORD

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'mistrytushar07@gmail.com'
app.config['MAIL_PASSWORD'] = EMAIL_PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = 'mistrytushar07@gmail.com'

mail = Mail(app)


@app.route('/forget/password', methods=['GET', 'POST'])
def forget_password():
    if request.method.upper() == 'POST':
        user_email = request.form.get('email')
        print(user_email)
        user_data_row = get_user_by_email(user_email)

        if user_data_row:
            this_user_id = user_data_row['user_id']
            this_user_name = user_data_row['username']
            password_in_hashed = user_data_row['password_hash']
            link = str(
                request.host +
                url_for(
                    'reset_password',
                    credentials='ED' +
                                this_user_name +
                                'RrEDCEDCRr' +
                                this_user_id +
                                'RrEDCEDCRr' +
                                password_in_hashed
                )
            )
            msg = Message(
                subject=f"{HTML_APP_TITLE.split(':')[0]}, Password Reset Request for: {this_user_name}",
                recipients=[user_email],
                body=f"""
Dear {this_user_name},
We have received your request for User Password Modification.

Follow this link to reset your password for your : {this_user_name} account.

{link}


---------------------------------------------
This email was automatically generated by "mProvMeds":
Support | Contact Form.


"""
            )

            print(msg)
            mail.send(msg)
            print("Request to forget password")
            flash(f'Email sent successfully!\nCheck Email for next Step!', 'success')
            return render_template(
                'login.html',
                appname=HTML_APP_TITLE,
                name_short_title=dot_env.APP_NAME
            )
    return render_template(
        'forget_password.html',
        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
    )


def get_password_from_credential(credential, index_to_be_get):
    if credential != '':
        list_from_credential_row = credential[2:].split('RrEDCEDCRr')
        user_name = list_from_credential_row[0]
        user_id = list_from_credential_row[1]
        user_password = list_from_credential_row[2]
        return user_name if index_to_be_get == 0 else user_id if index_to_be_get == 1 else user_password
    else:
        return None

@app.route('/service/reset/password/<credentials>', methods=['GET', 'POST'])
def reset_password(credentials):
    user_name = get_password_from_credential(credentials, 0)
    user_id = get_password_from_credential(credentials, 1)
    old_pass = get_password_from_credential(credentials, 2)
    user_row = get_user_by_username(user_name)
    print(user_row)
    print(user_name)
    print(user_id)
    print(old_pass)
    if user_row:
        if True:
            if request.method.upper() == 'POST':
                print(request.form.get('username'))
                print(request.form.get('email'))
                print(request.form.get('password1'))
                print(request.form.get('password'))
                print(request.form.get('confirm_password'))
                updated = False
                rows = []

                try:
                    with open('users.csv', 'r', newline='', encoding='utf-8') as file:
                        reading_all_rows = csv.reader(file)
                        for row in reading_all_rows:
                            if row and row[0] == str(user_id) and row[2] == request.form.get('email'):
                                row[3] = generate_password_hash(request.form.get('confirm_password'))
                                updated = True
                            rows.append(row)

                    if not updated:
                        print("No matching user found to update password.")
                        flash('Something went wrong... Invalid Confirmation', 'error')
                        return render_template(
                            'reset_password.html',
                            appname=HTML_APP_TITLE,
                            name_short_title=dot_env.APP_NAME,
                            get_old_password=old_pass
                        )
                    with open('users.csv', 'w', newline='', encoding='utf-8') as file:
                        writer = csv.writer(file)
                        writer.writerows(rows)

                    print(f"Password updated for user ID: {user_id}")
                    flash(f'Password Changed successfully! Login with new Password!', 'success')
                    return redirect(url_for('login'))

                except Exception as e:
                    print(f"Error updating password: {e}")
                    flash('Something went wrong... Nothing changed for Reset Request', 'error')
                    return render_template(
                        'reset_password.html',
                        appname=HTML_APP_TITLE,
                        name_short_title=dot_env.APP_NAME,
                        get_old_password=old_pass
                    )
            else:
                return render_template(
                    'reset_password.html',
                    appname=HTML_APP_TITLE,
                    name_short_title=dot_env.APP_NAME,
                    get_old_password=old_pass
                )
    else:
        flash('Invalid Confirmation Link... Bad Request', 'error')
    return render_template(
        'reset_password.html',
        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
        get_old_password=old_pass
    )


@app.route('/prediction/history')
def my_predictions():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_predictions = []
    try:
        with open('predictions.csv', 'r', newline='') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['user_id'] == session['user_id']:
                    user_predictions.append({
                        'symptoms': row['symptoms'].split(', ') if row['symptoms'] else [],
                        'diseases': row['predicted_diseases'].split(', ') if row['predicted_diseases'] else [],
                        'top_n': row['top_n'],
                        'timestamp': row['timestamp']
                    })
    except FileNotFoundError:
        pass

    user_predictions.reverse()
    return render_template(
        'mypredictions.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
        ver=APP_VERSION,
        updatedOn=UPDATED_ON,
        predictions=user_predictions,
        username=session.get('username'),
        email=get_user_by_username(session.get('username'))['email']
    )


@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('my_predictions'))


@app.route('/about-us')
def about():
    print(get_user_by_username(session.get('username'))['email'])
    return render_template(
        'about.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
        ver=APP_VERSION,
        updatedOn=UPDATED_ON,
        username=session.get('username'),
        email=get_user_by_username(session.get('username'))['email']
    )

@app.route('/debug/users')
def debug_users():
    if not app.config.get('DEBUG'):
        return "Debug mode disabled", 403

    try:
        with open('users.csv', 'r', newline='', encoding='utf-8') as file:
            content = file.read()
        return f"<pre>{content}</pre>"
    except FileNotFoundError:
        return "users.csv not found"

@app.route('/debug/check-user/<username>')
def debug_check_user(username):
    if not app.config.get('DEBUG'):
        return "Debug mode disabled", 403

    user = get_user_by_username(username)
    if user:
        safe_user = {k: v for k, v in user.items() if k != 'password_hash'}
        return jsonify(f"User found: {safe_user}")
    else:
        return f"User '{username}' not found"


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(app.static_folder, filename)


import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dot_env import MY_EMAIL_FOR_CONTACT, EMAIL_PASSWORD, APP_VERSION, UPDATED_ON, HTML_APP_TITLE


@app.route('/contact')
def contact():
    return render_template(
        'contact.html',

        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME
    )


@app.route('/contact/submit', methods=['POST'])
def contact_submit():
    try:
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        contact_type = request.form.get('contact_type', '').strip()
        subject = request.form.get('subject', '').strip()
        query = request.form.get('query', '').strip()
        priority = request.form.get('priority', 'low')
        subscribe = request.form.get('subscribe', 'no')

        if not all([name, email, contact_type, query]):
            flash('Please fill in all required fields.', 'error')
            return redirect(url_for('contact'))

        timestamp = datetime.now().strftime("%d/%m/%Y at %I:%M:%S %p")
        csv_data = {
            'timestamp': timestamp,
            'name': name,
            'email': email,
            'contact_type': contact_type,
            'subject': subject or f"{contact_type.title()} Inquiry",
            'query': query,
            'priority': priority,
            'subscribe': subscribe,
            'user_agent': request.headers.get('User-Agent', ''),
            'ip_address': request.remote_addr
        }

        csv_file = 'query.csv'
        file_exists = os.path.isfile(csv_file)

        with open(csv_file, 'a', newline='', encoding='utf-8') as file:
            fieldnames = ['timestamp', 'name', 'email', 'contact_type', 'subject',
                          'query', 'priority', 'subscribe', 'user_agent', 'ip_address']
            writer = csv.DictWriter(file, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(csv_data)

        try:
            send_contact_email(csv_data)
        except Exception as e:
            print(f"Email sending failed: {e}")

        flash(f'Thank you, {name}! Your message has been sent successfully. We\'ll get back to you within 24-48 hours.',
              'success')
        return redirect(url_for('contact'))

    except Exception as e:
        print(f"Contact form error: {e}")
        flash('Sorry, there was an error processing your request. Please try again.', 'error')
        return redirect(url_for('contact'))


def send_contact_email(data):
    msg = MIMEMultipart()
    msg['From'] = MY_EMAIL_FOR_CONTACT
    msg['To'] = MY_EMAIL_FOR_CONTACT
    msg['Subject'] = f"New Form Submission: {data['contact_type'].title().upper()} - {data['subject']}"
    body = f"""Contact Us form submission received:

📋 CONTACT DETAILS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Name: {data['name']}
Email: {data['email']}
Type: {data['contact_type'].title()}
Subject: {data['subject']}
Priority: {data['priority'].title()}
Subscribe: {data['subscribe']}
Timestamp: {data['timestamp']}

💬 MESSAGE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{data['query']}

🔍 TECHNICAL INFO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
IP Address: {data['ip_address']}
User Agent: {data['user_agent']}

---------------------------------------------
This email was automatically generated by "mProvMeds":
Support | Contact Form.
"""

    msg.attach(MIMEText(body, 'plain'))

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(MY_EMAIL_FOR_CONTACT, EMAIL_PASSWORD)
    text = msg.as_string()
    server.sendmail(MY_EMAIL_FOR_CONTACT, MY_EMAIL_FOR_CONTACT, text)
    server.quit()

@app.route('/admin/contacts')
def view_contacts():
    try:
        contacts = []
        if os.path.exists('query.csv'):
            with open('query.csv', 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                contacts = list(reader)
                contacts.reverse()

        return render_template(
            'admin_contacts.html',
            appname=HTML_APP_TITLE,
            name_short_title=dot_env.APP_NAME,
            ver=APP_VERSION,
            updatedOn=UPDATED_ON,
            contacts=contacts
        )
    except BaseException:
        flash('Error loading contacts.', 'error')
        return redirect(url_for('index'))


@app.route('/queries/all')
def view_all_queries():
    try:
        queries = []
        if os.path.exists('query.csv'):
            with open('query.csv', 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                queries = list(reader)
                print(f"Successfully read {len(queries)} queries from CSV")

                if queries:
                    print(f"First query keys: {list(queries[0].keys())}")
                    print(f"First query values: {list(queries[0].values())}")

                queries.reverse()
                for each_query in queries:
                    each_query['query'] = word_new_line_tag_html_safe(each_query['query'])
        return render_template('queries.html',


        appname=HTML_APP_TITLE,
        name_short_title=dot_env.APP_NAME,
                               ver=APP_VERSION,
                               updatedOn=UPDATED_ON,
                               queries=queries,
                               username=session.get('username'),
                               email=get_user_by_username(session.get('username'))['email'])
    except Exception:
        flash('Error loading queries.', 'error')
        return redirect(url_for('index'))


def word_new_line_tag_html_safe(text, max_width=30):
    if not text:
        return ""

    words = text.split()
    lines = []
    current_line = []
    current_length = 0

    for word in words:
        word_length = len(word)
        space_length = 1 if current_line else 0

        if current_length + space_length + word_length > max_width and current_line:
            lines.append(' '.join(current_line))
            current_line = [word]
            current_length = word_length
        else:
            current_line.append(word)
            current_length += space_length + word_length

    if current_line:
        lines.append(' '.join(current_line))

    return '\n'.join(lines)


def word_new_line_tag_simple(text, max_width=30):
    import textwrap
    if not text:
        return ""
    return '\n'.join(textwrap.wrap(text, width=max_width, break_long_words=False))


@app.route('/queries/delete', methods=['POST'])
def delete_query():
    timestamp = request.json.get('timestamp')

    try:
        queries = []
        if os.path.exists('query.csv'):
            with open('query.csv', 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                queries = [row for row in reader if row['timestamp'] != timestamp]

        if queries:
            fieldnames = queries[0].keys()
            with open('query.csv', 'w', newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(queries)
        else:
            with open('query.csv', 'w', newline='', encoding='utf-8') as file:
                fieldnames = ['timestamp', 'name', 'email', 'contact_type', 'subject',
                              'query', 'priority', 'subscribe', 'user_agent', 'ip_address']
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()

        return {'success': True}
    except Exception as e:
        return {'success': False, 'error': str(e)}, 500


if __name__ == '__main__':
    app.run(host='0.0.0.0',debug=True)
