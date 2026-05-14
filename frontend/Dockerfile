FROM node:18-alpine

WORKDIR /app

# 复制 package.json
COPY package.json .
COPY tsconfig.json .

# 安装依赖
RUN npm install

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 3000

# 启动命令
CMD ["npm", "start"]
