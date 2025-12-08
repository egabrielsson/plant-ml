FROM node:20-slim

# Working directory
WORKDIR /app

# Copy packages
COPY package*.json ./

# Install frontend dependencies
RUN npm install

COPY . .

# Expose port 5173
EXPOSE 5173

# Start Vite dev server
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

