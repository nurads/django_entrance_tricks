wsgi_app = "core.wsgi:app"

loglevel = "debug"

workers = 3
# The socket to bind
bind = "unix:/run/app.sock"

reload = True
accesslog = "/var/log/gunicorn/entrancetricks.log"
errorlog = "/var/log/gunicorn/error_entrancetricks.log"

capture_output = True

pidfile = "/var/run/gunicorn/entrancetricks.pid"

daemon = True

worker_class = "uvicorn_worker.UvicornWorker"
