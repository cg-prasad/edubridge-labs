import pymysql
from flask import Flask, render_template_string

app = Flask(__name__)

# ==========================================
# HARDCODED CREDENTIALS (For Lab Demo Only)
# ==========================================
DB_CONFIG = {
    'host': 'YOUR_RDS_ENDPOINT.rds.amazonaws.com',
    'user': 'admin',
    'password': 'YOUR_RDS_PASSWORD',
    'port': 3306,
    'cursorclass': pymysql.cursors.DictCursor
}
DB_NAME = 'lab_db'

def init_db():
    """Connects to RDS, creates the database/table, and populates sample data."""
    # 1. Connect to RDS without specifying a database yet
    connection = pymysql.connect(**DB_CONFIG)
    try:
        with connection.cursor() as cursor:
            # 2. Create database if it doesn't exist
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            cursor.execute(f"USE {DB_NAME}")
            
            # 3. Create table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    role VARCHAR(100) NOT NULL,
                    department VARCHAR(100) NOT NULL
                )
            """)
            
            # 4. Check if table is empty, then populate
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

# Simple HTML template for the web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AWS EC2 + RDS Lab</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 50px; background-color: #f4f6f9; }
        h1 { color: #232f3e; }
        .badge { background: #ff9900; color: white; padding: 5px 10px; border-radius: 4px; font-size: 0.9em; }
        table { width: 70%; border-collapse: collapse; margin-top: 20px; background: white; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #232f3e; color: white; }
        tr:hover { background-color: #f1f1f1; }
    </style>
</head>
<body>
    <h1>Employee Directory <span class="badge">Connected to RDS</span></h1>
    <p>Data fetched dynamically from private RDS instance via EC2 Python Flask app.</p>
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
    # Connect directly to the newly created database to read data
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
    print("Initializing database...")
    init_db()
    print("Starting web server on port 5000...")
    app.run(host='0.0.0.0', port=5000)