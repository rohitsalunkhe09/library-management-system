from flask import Flask, jsonify, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/users")
def users():
    return jsonify([
        {"id": 1, "name": "Rahul"},
        {"id": 2, "name": "Ankit"},
        {"id": 3, "name": "Priya"}
    ])

if __name__ == "__main__":
    app.run(debug=True)