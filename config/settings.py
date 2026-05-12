
import os
from dotenv import load_dotenv
from pathlib import Path



load_dotenv()


BASE_DIR = Path(__file__).resolve().parent.parent


SECRET_KEY = os.environ.get('django-insecure-md^e@x(brj4a&0h!@_iiw@jjmsas%ev1i1h5^oapt-)47*3qnt', 'django-insecure-cambiar-en-produccion')


DEBUG = os.environ.get('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost').split(',')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'inventario',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Base de datos Supabase (PostgreSQL)
# Esto era para para supabase, pero para facilitar pruebas locales con SQLite lo dejo comentado. Para producción, se debe configurar DATABASE_URL en el entorno.

#def _parse_db_url(url: str) -> dict:
#    """
#    Parsea DATABASE_URL al formato que espera Django.
#    Formato: postgresql://user:password@host:port/dbname
#    """
#    if not url:
#        return {
#            'NAME': 'ms_inventario_db',
#            'USER': 'postgres',
#            'PASSWORD': '',
#            'HOST': 'localhost',
#            'PORT': '5432',
#       }
#    from urllib.parse import urlparse
#    parsed = urlparse(url)
#    return {
#        'NAME': parsed.path.lstrip('/'),
#        'USER': parsed.username,
#        'PASSWORD': parsed.password,
#        'HOST': parsed.hostname,
#        'PORT': str(parsed.port),
#    }

#DATABASES = {
#    'default': {
#        'ENGINE': 'django.db.backends.postgresql',
#        'OPTIONS': {
#            'options': '-c search_path=public'
#        },
#        **_parse_db_url(os.environ.get('DATABASE_URL', '')),
#        'CONN_MAX_AGE': 0,
#   }
#}

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PARSER_CLASSES':   ['rest_framework.parsers.JSONParser'],
}

CORS_ALLOWED_ORIGINS = os.environ.get(
    'CORS_ALLOWED_ORIGINS', 'http://localhost:5173'
).split(',')

# URL del MS-Pedidos para comunicación entre microservicios
MS_PEDIDOS_URL = os.environ.get('MS_PEDIDOS_URL', 'http://localhost:8001')


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'es-cl'

TIME_ZONE = 'America/Santiago'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CSRF_COOKIE_NAME = 'csrftoken_inventario'
SESSION_COOKIE_NAME = 'sessionid_inventario'