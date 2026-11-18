FROM node:20-alpine

WORKDIR /app

# Cài đặt dependencies
COPY package*.json ./
RUN npm install

# Copy source code
COPY . .

ENV VITE_BACKEND_URL=http://web-backend:5000

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

