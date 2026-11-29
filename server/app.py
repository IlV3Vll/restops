import logging
import os
import secrets

from flask import Flask

from routes import main, purchase_orders, orders, employees, stock, chat, menus, statistics
from templating import init_templating

app = Flask(__name__)

# flash() 안내 문구는 서명된 쿠키(세션)에 실려 한 번만 표시된다. 서명에 쓰는 비밀 키는 .env 의 SECRET_KEY 로 정한다.
# 없으면 서버를 시작할 때마다 임의 값을 만든다 (재시작하면 남아 있던 안내가 사라질 뿐 동작에는 문제 없음.
# 워커를 여러 개 띄울 때는 반드시 같은 SECRET_KEY 를 지정할 것).
_secret = os.getenv('SECRET_KEY')
if not _secret:
    _secret = secrets.token_hex(32)
    logging.getLogger(__name__).warning("SECRET_KEY 가 없어 임시 키를 사용합니다. .env 에 SECRET_KEY 를 지정하세요.")
app.config['SECRET_KEY'] = _secret

init_templating(app)

# 분리한 블루프린트 등록
for module in (main, purchase_orders, orders, employees, stock, chat, menus, statistics):
    app.register_blueprint(module.bp)

if __name__ == '__main__':
    app.run(debug=True, port=5000)