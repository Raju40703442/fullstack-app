from services.payments.api.routes import router
from services.payments.db.bootstrap import initialize
from services.shared.core.app import create_service_app

app = create_service_app("ShopEasy Payments Service", router, initialize)
