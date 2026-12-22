from services.catalog.api.routes import router
from services.catalog.db.bootstrap import initialize
from services.shared.core.app import create_service_app

app = create_service_app("ShopEasy Catalog Service", router, initialize)
