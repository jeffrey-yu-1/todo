import sqlite3
import datetime
from flask import Flask, request, jsonify, g

"""
Create a Domain class for Tasks
Add unit/Integration testing
Create an error handling interface so we can have unique errors that are more specific
Create a caching layer/ do some db indexing 
Have multiple databases across many regions. Connect to local db
Add a logic layer for connecting to "local" db
maintain parity between databases
Create a docker setup
build scripts to automatically run testing and deploy the app
flyway for db deployments
research into async processes on python
have a pool of processes
add logging software like sumo logic to report traffic and erorrs
use aws built in telemetry and usage logs
centralize logging on a dashboard
create a dev instance thats identical to prod (docker helps in that)
"""




# Make this env variable and move to config file
DATABASE = 'todos.db'

# Make base url be /api
app = Flask(__name__, static_folder='public', static_url_path='')

@app.route('/')
def index():
    return app.send_static_file('index.html')

# Move db access to dao file and make it an interface
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    # Dont create table every time trying to connect to the db
    # This should be handled by a flyway script, or some other database management tool
    db.execute("""
               CREATE TABLE IF NOT EXISTS todos (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     title TEXT NOT NULL,
                     completed INTEGER NOT NULL DEFAULT 0,
                     created_at TEXT NOT NULL
                   )
               """)
    db.commit()
    return db
# Break these out into two separate functions, one for GET one for POST for readability
# Make this a controller layer, add logic into service layer
@app.route('/api/tasks', methods=['GET', 'POST'])
def handle_tasks():
    # Move all db connections and interactions to dao file
    db = get_db()

    if request.method == 'POST':

        data = request.get_json()
        # Move data validation to a separate method
        if not data or 'title' not in data:
            return jsonify({'error': 'Title is required'}), 400

        title = data['title']
        # Move to service
        created_at = datetime.datetime.now().isoformat()

        # This should be moved to a dao layer call it OrderRepository
        cursor = db.execute(
            'INSERT INTO todos (title, created_at) VALUES (?, ?)',
            (title, created_at)
        )
        db.commit()
        
        return jsonify({
            'id': cursor.lastrowid,
            'title': title,
            'completed': 0,
            'created_at': created_at
        }), 201

    else:
        # This should be moved to a dao layer call it OrderRepository
        cursor = db.execute('SELECT id, title, completed, created_at FROM todos ORDER BY created_at DESC')
        tasks = [dict(row) for row in cursor.fetchall()]
        return jsonify(tasks)

# Break these out into seperate methods
@app.route('/api/tasks/<int:task_id>', methods=['PATCH', 'DELETE'])
def handle_task(task_id):
    # Move all db connections and interactions to dao file
    db = get_db()
    if request.method == 'PATCH':
        data = request.get_json()
        # Move validation to separate method
        if 'completed' not in data:
            return jsonify({'error': 'Missing "completed" field'}), 400

        # Move to service layer
        # Convert boolean to integer (1 for true, 0 for false)
        completed = 1 if data['completed'] else 0
        # Move to dao layer
        db.execute(
            'UPDATE todos SET completed = ? WHERE id = ?',
            (completed, task_id)
        )
        db.commit()
        return jsonify({'message': 'Task updated successfully'})

    elif request.method == 'DELETE':
        # Move to dao layer
        db.execute('DELETE FROM todos WHERE id = ?', (task_id,))
        db.commit()
        return jsonify({'message': 'Task deleted successfully'})


# Create an Application class with main run
if __name__ == '__main__':
    # Port should be env variable
    # Same with debug
    app.run(debug=True, port=3000)