from flask import Flask,request,jsonify

app = Flask(__name__)
reports = []
@app.route("/")

def home():
    return "hello from my server"

@app.route("/status")
def status():
    return "status page"

@app.route("/add", methods = ["POST"])
def add():
    data = request.get_json()
    reports.append(data)
    return jsonify({"ok": True})

@app.route("/reports")
def allReq():
    return jsonify(reports)
app.run(port = 5000)

