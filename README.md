# Snip: short links that expire

A serverless URL shortener. Paste a long link, choose how long it should work, and share the short one.

## Features

- Short 7-character codes
- Links that expire after 1 day, 7 days, 30 days or 1 year
- Accepts only `http` and `https` URLs, up to 2,048 characters
- Light and dark mode
- No server to manage

<img width="1901" height="937" alt="image" src="https://github.com/user-attachments/assets/87ee0947-46ea-401e-a7d2-e9c1627c362b" />


## Architecture

```mermaid
flowchart LR
    U[Browser] -->|POST /links| G[API Gateway]
    U -->|GET /code| G
    G --> L[Lambda, Python]
    L --> D[(DynamoDB)]
```

| Layer | Technology |
|---|---|
| Front end | HTML, CSS, JavaScript |
| API | Amazon API Gateway (HTTP API) |
| Compute | AWS Lambda (Python) |
| Storage | Amazon DynamoDB |

## Project structure

```
.
├── index.html           # Web page
├── lambda_function.py   # API logic
└── README.md
```

## API

### Create a link

`POST /links`

```json
{ "url": "https://example.com/a/very/long/page", "days": 7 }
```

`days` is optional (1 to 365, default 30). Response, `201 Created`:

```json
{ "code": "aB3xY9z", "shortUrl": "https://<api-domain>/aB3xY9z" }
```

### Open a link

`GET /{code}` returns a `302` redirect, or `404` if the code is unknown or expired.

## Setup

### 1. DynamoDB

Create a table with the partition key `code` (String). Turn on **Time to Live** using the `expiresAt` attribute.

### 2. Lambda

- Create a Python function and paste in `lambda_function.py`.
- Add the environment variable `TABLE_NAME` with your table's name.
- Allow the execution role to use `dynamodb:GetItem` and `dynamodb:PutItem` on the table.

### 3. API Gateway

Create an HTTP API with the routes `POST /links` and `GET /{code}`, both connected to the Lambda. Under **CORS**, set:

| Setting | Value |
|---|---|
| Allow-Origin | Your site's address (`*` while testing) |
| Allow-Methods | `POST` |
| Allow-Headers | `content-type` |

### 4. Front end

In `index.html`, set `API_URL` to your API's invoke URL (no trailing slash), then deploy to Netlify or Vercel.

## Run locally

```bash
python -m http.server 8000
```

Open `http://localhost:8000`. The page still calls your deployed API.

## Security

Anyone can create links, because there is no access token. Before sharing the site:

- Set a throttling limit on `POST /links`
- Create an AWS budget alert
- Delete harmful links from the DynamoDB table when you find them

## Troubleshooting

| Problem | What to check |
|---|---|
| CORS error | CORS settings match the table above |
| `404 unknown route` | Route names are exactly `POST /links` and `GET /{code}` |
| `500` error | Lambda logs in CloudWatch, `TABLE_NAME` and role permissions |
| Too many requests | The throttling limit was reached; wait and retry |
