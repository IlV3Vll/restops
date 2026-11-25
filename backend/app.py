from flask import Flask

from routes import main, purchase_orders, orders, employees, stock

app = Flask(__name__)

# 분리한 블루프린트 등록
app.register_blueprint(main.bp)
app.register_blueprint(purchase_orders.bp)
app.register_blueprint(orders.bp)
app.register_blueprint(employees.bp)
app.register_blueprint(stock.bp)

if __name__ == '__main__':
    app.run(debug=True, port=5000)