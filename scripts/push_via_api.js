// 通过 GitHub API 上传文件（绕过 git push 的网络问题）
const fs = require('fs');
const path = require('path');
const https = require('https');

const REPO = process.env.REPO_OVERRIDE || 'yaorenyi/chronicle';
const TOKEN = process.argv[2];
const files = process.argv.slice(3);

function req(method, apiPath, body) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const opts = {
      hostname: 'api.github.com',
      path: apiPath,
      method,
      headers: {
        'Authorization': 'Bearer ' + TOKEN,
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'chronicle-sync',
        'Content-Type': 'application/json',
      },
    };
    if (data) opts.headers['Content-Length'] = Buffer.byteLength(data);
    const r = https.request(opts, (res) => {
      let s = '';
      res.on('data', (d) => (s += d));
      res.on('end', () => {
        try { resolve({ status: res.statusCode, body: JSON.parse(s) }); }
        catch (e) { resolve({ status: res.statusCode, body: s }); }
      });
    });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

(async () => {
  for (const f of files) {
    const content = fs.readFileSync(f).toString('base64');
    // 查现有文件拿 sha
    let sha = null;
    const g = await req('GET', `/repos/${REPO}/contents/${f}`);
    if (g.status === 200 && g.body && g.body.sha) sha = g.body.sha;

    const payload = { message: `chore: 更新 ${path.basename(f)}（自定义域名 blog.wolkasem.cn）`, content };
    if (sha) payload.sha = sha;

    const r = await req('PUT', `/repos/${REPO}/contents/${f}`, payload);
    if (r.status === 200 || r.status === 201) {
      console.log(`OK   ${f}  -> ${r.body.commit.sha.slice(0, 8)}`);
    } else {
      console.log(`FAIL ${f}  HTTP=${r.status} ${JSON.stringify(r.body).slice(0, 160)}`);
    }
  }
})();