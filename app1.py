import json
import boto3
import pymysql
from botocore.exceptions import ClientError
from flask import Flask, render_template_string

app = Flask(__name__)

# ==========================================
# AWS SECRETS MANAGER CONFIGURATION
# ==========================================
SECRET_NAME = "rds-lab/db-credentials"
REGION_NAME = "YOUR_AWS_REGION"  # e.g., "us-east-1" or "ap-south-1"
DB_NAME = "lab_db"

def get_db_credentials():
    """Fetches RDS credentials securely from AWS Secrets Manager."""
    session = boto3.session.Session()
    client = session.client(service_name='secretsmanager', region_name=REGION_NAME)

    try:
        response = client.get_secret_value(SecretId=SECRET_NAME)
        secret = json.loads(response['SecretString'])
        return {
            'host': secret['host'],
            'user': secret['username'],
            'password': secret['password'],
            'port': int(secret.get('port', 3306)),
            'cursorclass': pymysql.cursors.DictCursor
        }
    except ClientError as e:
        print(f"Failed to retrieve secret from AWS Secrets Manager: {e}")
        raise

# Fetch credentials once at startup
DB_CONFIG = get_db_credentials()

def init_db():
    """Connects to RDS, creates the database/table, and populates sample data."""
    connection = pymysql.connect(**DB_CONFIG)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
            cursor.execute(f"USE `{DB_NAME}`")
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    role VARCHAR(100) NOT NULL,
                    department VARCHAR(100) NOT NULL
                )
            """)
            
            cursor.execute("SELECT COUNT(*) AS count FROM employees")
            if cursor.fetchone()['count'] == 0:
                sample_data = [
                    ('Alice Johnson', 'Cloud Architect', 'Infrastructure'),
                    ('Bob Smith', 'DevOps Engineer', 'Platform'),
                    ('Charlie Davis', 'Database Admin', 'Data'),
                    ('Diana Prince', 'Security Analyst', 'InfoSec')
                ]
                cursor.executemany(
                    "INSERT INTO employees (name, role, department) VALUES (%s, %s, %s)",
                    sample_data
                )
                connection.commit()
                print("Database populated with initial data.")
            else:
                print("Database already contains data.")
    finally:
        connection.close()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AWS EC2 + RDS Lab (Secured)</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 50px; background-color: #f4f6f9; }
        h1 { color: #232f3e; }
        .badge { background: #1d8102; color: white; padding: 5px 10px; border-radius: 4px; font-size: 0.9em; }
        table { width: 70%; border-collapse: collapse; margin-top: 20px; background: white; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #232f3e; color: white; }
        tr:hover { background-color: #f1f1f1; }
    </style>
</head>
<body>
    <h1>Employee Directory <span class="badge">Secured via Secrets Manager</span></h1>
    <p>Credentials retrieved dynamically via EC2 IAM Role — zero hardcoded secrets.</p>
    <table>
        <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Role</th>
            <th>Department</th>
        </tr>
        {% for emp in employees %}
        <tr>
            <td>{{ emp.id }}</td>
            <td>{{ emp.name }}</td>
            <td>{{ emp.role }}</td>
            <td>{{ emp.department }}</td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
"""

@app.route('/')
def index():
    db_config_with_db = DB_CONFIG.copy()
    db_config_with_db['database'] = DB_NAME
    
    connection = pymysql.connect(**db_config_with_db)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM employees")
            employees = cursor.fetchall()
    finally:
        connection.close()
        
    return render_template_string(HTML_TEMPLATE, employees=employees)

if __name__ == '__main__':
    print("Fetching credentials from Secrets Manager and initializing database...")
    init_db()
    print("Starting web server on port 5000...")
    app.run(host='0.0.0.0', port=5000)