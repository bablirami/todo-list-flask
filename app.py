from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///db.sqlite"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.secret_key = "dev"  # for flash messages

db = SQLAlchemy(app)

class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    complete = db.Column(db.Boolean, default=False, nullable=False)
    priority = db.Column(db.Integer, default=1, nullable=False)  # 1=low,2=medium,3=high
    deadline = db.Column(db.DateTime, nullable=True)
    category = db.Column(db.String(50), nullable=True)  # simple free-text category

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "all")
    prio = request.args.get("priority", type=int)
    category = request.args.get("category", "").strip()

    query = Todo.query

    if q:
        query = query.filter(Todo.title.ilike(f"%{q}%"))
    if status == "open":
        query = query.filter(Todo.complete.is_(False))
    elif status == "done":
        query = query.filter(Todo.complete.is_(True))
    if prio:
        query = query.filter(Todo.priority == prio)
    if category:
        query = query.filter(Todo.category == category)

    todos = query.order_by(
        Todo.complete.asc(),
        Todo.priority.desc(),
        Todo.deadline.asc().nullslast(),
        Todo.id.desc(),
    ).all()

    # Build category list from existing tasks
    categories = [c[0] for c in db.session.query(Todo.category).distinct().order_by(Todo.category).all() if c[0]]

    return render_template("index.html",
                           todos=todos, q=q, status=status, prio=prio,
                           category=category, categories=categories, now=datetime.utcnow())

@app.post("/add")
def add():
    title = (request.form.get("title") or "").strip()
    if not title:
        flash("Title is required", "error")
        return redirect(url_for("home"))
    description = (request.form.get("description") or "").strip() or None
    priority = int(request.form.get("priority", 1))
    deadline_raw = request.form.get("deadline") or None
    deadline = datetime.fromisoformat(deadline_raw) if deadline_raw else None
    category = (request.form.get("category") or "").strip() or None

    todo = Todo(title=title, description=description, priority=priority,
                deadline=deadline, category=category)
    db.session.add(todo)
    db.session.commit()
    flash("Task added", "success")
    return redirect(url_for("home"))

@app.get("/toggle/<int:todo_id>")
def toggle(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    todo.complete = not todo.complete
    db.session.commit()
    return redirect(request.referrer or url_for("home"))

@app.get("/delete/<int:todo_id>")
def delete(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    db.session.delete(todo)
    db.session.commit()
    flash("Task deleted", "success")
    return redirect(url_for("home"))

@app.route("/edit/<int:todo_id>", methods=["GET", "POST"])
def edit(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        if not title:
            flash("Title is required", "error")
            return redirect(url_for("edit", todo_id=todo.id))
        todo.title = title
        todo.description = (request.form.get("description") or "").strip() or None
        todo.priority = int(request.form.get("priority", 1))
        deadline_raw = request.form.get("deadline") or None
        todo.deadline = datetime.fromisoformat(deadline_raw) if deadline_raw else None
        todo.category = (request.form.get("category") or "").strip() or None
        db.session.commit()
        flash("Task updated", "success")
        return redirect(url_for("home"))
    return render_template("edit.html", t=todo)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
