FROM public.ecr.aws/lambda/python:3.11

WORKDIR /var/task

RUN dnf install -y gcc gcc-c++ make rust cargo || yum install -y gcc gcc-c++ make rust cargo

COPY requirements-lambda.txt .
RUN python -m pip install --upgrade pip setuptools wheel && \
    python -m pip install --no-cache-dir -r requirements-lambda.txt

COPY . .

CMD ["lambda_handler.lambda_handler"]
