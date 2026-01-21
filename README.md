## Library Management System (Flask)
A simple **Library Management System** built with Flask, designed to manage books, members, and issue/return records via a web interface.

### Features:
- Add, edit, delete books
- Manage members/students
- Issue and return books
- Admin login panel
- Basic dashboard and reports

## 1. Installation
Clone the repository and install dependencies:

```
bash
git clone https://github.com/PratyanshSrivastava/LibraryManagement
python -m pip install -r requirements.txt
```
Make sure you are using Python 3.8+ and have pip installed.

## 2. Database Setup
Create a new MySQL (or your chosen RDBMS) database.
Import the schema from schema.sql:

Then update the .env with desired details.

## 3. Running the Application
Start the Flask development server:
```
python app.py
```

or

```
flask run
```

By default, the app runs at:
```
http://127.0.0.1:5000
```

## 4. Default Admin Credentials
Use the following credentials to log in to the admin panel:
Username: admin
Password: password123

For security, change these credentials in the .env

---

# SCREENSHOTS

## 📱 Screenshots

![Screenshot 1](screenshots/1.jpg)

---

![Screenshot 2](screenshots/2.jpg)

---

![Screenshot 3](screenshots/3.jpg)

---

![Screenshot 4](screenshots/4.jpg)

---

![Screenshot 5](screenshots/5.jpg)
