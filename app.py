from flask import Flask, render_template

app = Flask(__name__)

@app.route('/')
def dashboard():
    cards = [
        {"icon": "fas fa-cookie", "label": "Makanan", "value": "120.000"},
        {"icon": "fas fa-coffee", "label": "Minuman", "value": "98.000"},
        {"icon": "fas fa-box", "label": "Produk Lainnya", "value": "45.000"},
    ]
    return render_template("index.html", cards=cards)

if __name__ == '__main__':
    app.run(debug=True)
