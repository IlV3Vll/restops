from flask import Flask

from routes import main, purchase_orders, orders, employees, stock, chat, menus, statistics
from templating import init_templating

app = Flask(__name__)
init_templating(app)

# 분리한 블루프린트 등록
for module in (main, purchase_orders, orders, employees, stock, chat, menus, statistics):
    app.register_blueprint(module.bp)

if __name__ == '__main__':
    app.run(debug=True, port=5000)