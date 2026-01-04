from flask import Flask
app = Flask(__name__)

@app.route('/')
def hello():
    return "DarkWeb Monitor is working!"

if __name__ == '__main__':
    app.run(debug=True, port=5000)
