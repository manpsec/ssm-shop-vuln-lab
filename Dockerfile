FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping dnsutils curl net-tools && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python init_db.py

# Server config and internal files
RUN printf '[database]\nhost=db.ssmshop.internal\nport=5432\nname=ssmshop_prod\nuser=app_user\npassword=Wx9#mKqL2$vT\n\n[cache]\nhost=redis.ssmshop.internal\nport=6379\n' > /etc/ssmshop.conf && chmod 640 /etc/ssmshop.conf
RUN printf 'SSM Shop — Internal Notes\n=========================\nAWS key (legacy): AKIA4XAMPLEKEYID7XYZ\nSecret: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n\nTODO: rotate before Q1 audit\nMigration scheduled: 2024-02-10\n' > /app/files/internal_notes.txt
RUN printf 'INV-2024-00891\nDate: 2024-01-15\nCustomer: john_doe\nItem: Laptop Pro 15" x1\nAmount: $1299.99\nStatus: PAID\n' > /app/files/invoice_1.txt
RUN printf 'INV-2024-00892\nDate: 2024-01-18\nCustomer: alice\nItem: Wireless Headphones x1\nAmount: $299.99\nStatus: PAID\n' > /app/files/invoice_2.txt

EXPOSE 5000

CMD ["python", "app.py"]
