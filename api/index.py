import os
import sys
from pathlib import Path

# Proje kökünü import yoluna ekle (Vercel fonksiyonu api/ klasöründen çalışır).
sys.path.append(str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

# Vercel bu değişkeni arar.
app = get_wsgi_application()
