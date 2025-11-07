const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const cors = require('cors');
const path = require('path');

const app = express();
const port = 3000;

// 启用 CORS
app.use(cors());

// 静态文件服务
app.use(express.static(path.join(__dirname)));

// 代理配置
app.use('/api', createProxyMiddleware({
    target: 'https://test.paipai2.xinjiaxianglao.com',
    changeOrigin: true,
    pathRewrite: {
        '^/api': '/api'
    },
    onProxyRes: function(proxyRes, req, res) {
        // 移除重复的 CORS 头
        proxyRes.headers['access-control-allow-origin'] = '*';
    }
}));

app.listen(port, () => {
    console.log(`代理服务器运行在 http://localhost:${port}`);
}); 