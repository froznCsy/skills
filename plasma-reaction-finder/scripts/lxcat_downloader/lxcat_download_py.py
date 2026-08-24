# -*- coding: utf-8 -*-
"""LXCat 截面数据纯 HTTP 下载器 —— 零依赖（仅 Python 标准库）

模拟 LXCat 分步表单向导，下载指定数据库/物种的原生截面数据文件。
不依赖 Playwright / chromium / 任何第三方包。

用法:
  python lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>
  python lxcat_download_py.py --db MORGAN --list-species
  python lxcat_download_py.py --list-dbs

向导步骤（对应 lxcat_download_guide.md）:
  Step1 set_type.php      选数据类型(cs=截面) + 物种类(elec/ions)
  Step2 set_databases.php 选数据库(db[])
  Step3 set_specB.php     选物种(spec[])  —— 支持基态/激发态
  Step4 set_groups.php    选数据组(gr[])
  Step5 set_processes.php 选过程(proc[])
  Step6 how_reference.php 条款确认(点 YES)
  Step7 重新提交 set_processes.php -> 跳转 /cache/<id>/ 输出页
  Step8 抓取 txt
"""
import urllib.request
import urllib.parse
import urllib.error
import http.cookiejar
import ssl
import re
import sys
import os
import time
import json

BASE = "https://nl.lxcat.net"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36")

# 常用数据库 key -> LXCat id（与 lxcat_download.js 一致）
DB_IDS = {
    'BOLOS': '1', 'BSR': '2', 'BIAGI': '6', 'BIAGIV7.1': '3',
    'BORDAGE': '7', 'CHRISTOPHOROU': '154', 'FLINDERS': '10',
    'HAYASHI': '11', 'IAEA-ALADDIN': '157', 'IST-LISBON': '12',
    'ITM': '12', 'ITIKAWA': '13', 'LAPORTA': '433', 'MORGAN': '16',
    'NGFSRDW': '17', 'PHELPS': '19', 'PUECH': '20', 'QUANTEMOL': '21',
    'SIGLO': '22', 'TRINITI': '24', 'VIEHLAND': '26',
}


class LXCatSession:
    def __init__(self, timeout=180):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        self.cj = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj))
        self.op.addheaders = [("User-Agent", UA)]
        self.timeout = timeout
        self.last_url = None

    def req(self, path, data=None, referer=None, timeout=None):
        url = path if path.startswith("http") else BASE + path
        headers = {}
        if referer:
            headers["Referer"] = referer
        body = urllib.parse.urlencode(data, doseq=True).encode() if data else None
        r = urllib.request.Request(url, data=body, headers=headers,
                                   method="POST" if data else "GET")
        try:
            resp = self.op.open(r, timeout=timeout or self.timeout)
        except urllib.error.HTTPError as e:
            return e.code, e.geturl(), (e.read().decode("utf-8", "replace") if e.fp else "")
        self.last_url = resp.geturl()
        return resp.status, resp.geturl(), resp.read().decode("utf-8", "replace")

    # ---- 工具 ----
    @staticmethod
    def forms(html):
        return [m.group(1) for m in re.finditer(
            r'<form[^>]*action=["\']?([^"\'>\s]+)["\']?[^>]*>', html)]

    @staticmethod
    def title(html):
        t = re.search(r'<title>([^<]*)</title>', html)
        return t.group(1) if t else '?'

    @staticmethod
    def spec_items(html):
        """(id, name) 列表: <input value=ID .../><p class="input spec">NAME</p>"""
        return re.findall(
            r'<input type="checkbox" name="spec\[\]" value="(\d+)"[^>]*/>'
            r'\s*<p class="input spec">([^<]+)</p>', html)

    @staticmethod
    def cb_vals(html, name):
        return re.findall(r'<input[^>]*name=["\']' + re.escape(name) +
                          r'["\'][^>]*value=["\']([^"\']+)', html)

    # ---- 向导 ----
    def start(self):
        """建立 session 并打开数据页"""
        self.req(BASE + "/home/")
        st, url, html = self.req(BASE + "/data/")
        if st != 200:
            raise RuntimeError(f"data page failed: {st}")
        return html

    def step_set_type(self, data_type="cs"):
        st, url, html = self.req("/data/set_type.php",
                                 {"type": data_type, "spec[]": ["elec", "ions"]},
                                 referer=BASE + "/data/")
        if "set_databases.php" not in html:
            raise RuntimeError(f"set_type did not advance (got: {self.title(html)})")
        return html

    def step_set_databases(self, db_ids):
        st, url, html = self.req("/data/set_databases.php",
                                 {"db[]": db_ids}, referer=self.last_url)
        if "set_specB.php" not in html:
            raise RuntimeError(f"set_databases did not advance (got: {self.title(html)})")
        return html

    def step_set_specB(self, spec_ids):
        st, url, html = self.req("/data/set_specB.php",
                                 {"spec[]": spec_ids}, referer=self.last_url)
        return st, url, html

    def step_set_groups(self, html=None):
        """勾选全部数据组。html: 当前页（含 gr[] checkbox）。"""
        st = 200
        url = self.last_url or (BASE + "/data/set_groups.php")
        if html is None:
            st, url, html = self.req("/data/set_groups.php", referer=self.last_url)
        if any("set_groups.php" in f for f in self.forms(html)):
            vals = self.cb_vals(html, "gr[]")
            if vals:
                st, url, html = self.req("/data/set_groups.php",
                                         {"gr[]": vals}, referer=self.last_url)
        return st, url, html

    def step_set_processes(self, html=None):
        """勾选全部过程。html: 当前页（含 proc[] checkbox）。"""
        st = 200
        url = self.last_url or (BASE + "/data/set_processes.php")
        if html is None:
            st, url, html = self.req("/data/set_processes.php", referer=self.last_url)
        if any("set_processes.php" in f for f in self.forms(html)):
            vals = self.cb_vals(html, "proc[]")
            if vals:
                st, url, html = self.req("/data/set_processes.php",
                                         {"proc[]": vals}, referer=self.last_url)
        return st, url, html

    def agree_terms(self, html):
        """检测条款页并点 YES（优先带 ref 参数的确认链接）"""
        # 优先: 文本含 YES/read/understood 且带 ref 参数的链接
        m = re.search(
            r'<a[^>]*href=["\']([^"\']*how_reference[^"\']*ref\d?=[^"\']+)["\']'
            r'[^>]*>\s*(?:YES[^<]*|.*read.*understood[^<]*)</a>', html, re.I | re.S)
        # 其次: 任意带 ref 参数的 how_reference 链接
        if not m:
            m = re.search(r'<a[^>]*href=["\']([^"\']*how_reference[^"\']*ref\d?=[^"\']+)["\']',
                          html, re.I)
        if m:
            href = m.group(1)
            if not href.startswith("http"):
                href = BASE + href
            st, url, html = self.req(href, referer=self.last_url)
            print("    [terms] accepted ->", self.title(html))
            time.sleep(1)
        return html

    def wait_for_cache(self, html, max_wait=90):
        """轮询直到进入 /cache/<id>/ 页面"""
        deadline = time.time() + max_wait
        while time.time() < deadline:
            if "/cache/" in self.last_url:
                return self.last_url, html
            # 检查 meta refresh
            m = re.search(r'<meta[^>]*http-equiv=["\']refresh["\'][^>]*content=["\']'
                          r'(\d+);\s*url=([^"\']+)', html, re.I)
            if m:
                time.sleep(float(m.group(1)) + 0.5)
                st, url, html = self.req(m.group(2), referer=self.last_url)
                continue
            st, url, html = self.req(self.last_url, referer=self.last_url)
            time.sleep(2)
        raise RuntimeError("timeout waiting for /cache/ output")

    def fetch_txt(self, html):
        """从输出页抓 txt 链接内容"""
        m = re.search(r'<a[^>]*href=["\']([^"\']*\.txt[^"\']*)["\']', html, re.I)
        if not m:
            # 输出页常见 'Cross section.txt'
            m = re.search(r'href=["\']([^"\']+)["\'][^>]*>\s*(?:Cross section\.txt|txt)',
                          html, re.I)
        if not m:
            raise RuntimeError(f"txt link not found on {self.last_url}")
        href = m.group(1)
        # 相对路径基于当前输出页 URL 解析（如 /cache/<id>/Cross section.txt）
        href = urllib.parse.urljoin(self.last_url, href)
        # 文件名含空格等，需 URL 编码（保留已有 %xx 转义）
        href = re.sub(r'[^A-Za-z0-9:/?#\[\]@!$&\'()*+,;=%._~-]',
                      lambda c: urllib.parse.quote(c.group(0)), href)
        st, url, content = self.req(href, referer=self.last_url, timeout=120)
        return content

    # ---- 主流程 ----
    def download(self, db_key, species, out_dir):
        db_id = DB_IDS.get(db_key.upper())
        if not db_id:
            raise RuntimeError(f"Unknown db {db_key}. Known: {list(DB_IDS)}")
        print(f"[0] start wizard, db={db_key}(id={db_id}) species={species}")
        self.start()
        self.step_set_type("cs")
        print("[1] set_type OK")
        self.step_set_databases([db_id])
        print("[2] set_databases OK")
        st, url, html = self.step_set_specB([])  # 先空提交看物种页
        # 找物种 id
        items = self.spec_items(html)
        match = None
        for vid, name in items:
            if name.strip().upper() == species.upper():
                match = vid
                break
        if match is None:
            print(f"[!] species '{species}' not found in {db_key}. Available:")
            for vid, name in items:
                print(f"      id={vid:>4}  {name}")
            raise RuntimeError(f"species {species} not found in {db_key}")
        print(f"[3] species found: {species} id={match}")
        st, url, html = self.step_set_specB([match])
        # 条款页可能在 species 选择后出现
        html = self.agree_terms(html)
        # 可能回到 set_specB，需要重选
        if any("set_specB.php" in f for f in self.forms(html)):
            st, url, html = self.step_set_specB([match])
        print("[4] set_specB OK")
        st, url, html = self.step_set_groups(html)
        html = self.agree_terms(html)
        if any("set_groups.php" in f for f in self.forms(html)):
            st, url, html = self.step_set_groups(html)
        print("[5] set_groups OK")
        st, url, html = self.step_set_processes(html)
        print("[6] set_processes OK")
        html = self.agree_terms(html)
        # 重新提交 processes -> cache
        if any("set_processes.php" in f for f in self.forms(html)):
            vals = self.cb_vals(html, "proc[]")
            st, url, html = self.req("/data/set_processes.php",
                                     {"proc[]": vals}, referer=self.last_url)
            html = self.agree_terms(html)
        print("[7] waiting for /cache/ output...")
        cache_url, html = self.wait_for_cache(html)
        print(f"[8] output URL: {cache_url}")
        content = self.fetch_txt(html)
        os.makedirs(out_dir, exist_ok=True)
        safe = re.sub(r'[^A-Za-z0-9]', '_', species)
        fp = os.path.join(out_dir, f"{safe}_{db_key.lower()}_xsecs.txt")
        with open(fp, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[DONE] saved {fp} ({len(content)} chars)")
        return fp

    def list_species(self, db_key):
        db_id = DB_IDS.get(db_key.upper())
        if not db_id:
            raise RuntimeError(f"Unknown db {db_key}")
        self.start()
        self.step_set_type("cs")
        self.step_set_databases([db_id])
        st, url, html = self.step_set_specB([])
        for vid, name in self.spec_items(html):
            print(f"  id={vid:>4}  {name}")

    def list_dbs(self):
        self.start()
        html = self.step_set_type("cs")
        items = re.findall(
            r'<input checked="checked" type="checkbox" name="db\[\]" value="(\d+)"[^>]*/>'
            r'\s*<p class="input">([^<]+)</p>', html)
        for vid, name in items:
            print(f"  id={vid:>4}  {name}")


def main():
    args = sys.argv[1:]
    def get(flag, default=None):
        for i, a in enumerate(args):
            if a == flag:
                return args[i+1] if i+1 < len(args) else default
        return default
    s = LXCatSession()
    try:
        if "--list-dbs" in args:
            s.list_dbs()
            return
        if "--list-species" in args:
            s.list_species(get("--db", "MORGAN"))
            return
        db = get("--db", "MORGAN")
        species = get("--species")
        out = get("--out", ".")
        if not species:
            print(__doc__)
            return
        s.download(db, species, out)
    except Exception as e:
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
