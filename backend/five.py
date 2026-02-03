from DrissionPage import ChromiumPage, ChromiumOptions
from loguru import logger
import time
import socket
import os
import json
import re
import redis
from curl_cffi import requests
import requests as normal_requests
from retrying import retry
from copy import deepcopy
from random import uniform, randint
from bs4 import BeautifulSoup as bs4
from bs4 import NavigableString, Tag, Comment
import pandas as pd
from urllib.parse import urlencode
from datetime import datetime
from html import unescape
from typing import Dict, Any
from urllib.parse import urlparse, parse_qs,urlencode
import base64
import json
import hashlib
import html
# import PyPDF2

from db.SqlClient import SqlClient
from db.RedisClient import RedisClient

# from minio_master import upload_file

redis_cli = RedisClient()
sql_cli = SqlClient()
conn, cursor = sql_cli.get_conn()

mouse_state = {"x": randint(200, 600), "y": randint(200, 600)}


class ClinicalTrialsArenaSpider:

    def __init__(self):
        self.redis_key = "ClinicalTrialsArena"
        self.requests = requests.Session()
        # self.sql_cli=SqlClient()
        self.root_website = "https://www.clinicaltrialsarena.com"
        self.headers = {
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36",
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "priority": "u=1, i",
            "sec-ch-ua": r"\"Google Chrome\";v=\"143\", \"Chromium\";v=\"143\", \"Not A(Brand\";v=\"24\"",
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": r"\"Windows\"",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "x-aws-waf-token": "7c5d5961-2b31-4cc7-9626-6e16d90225c4:AAoAeM4+OrcBAAAA:D0uiQfufN3sfr8Q6w6hXgjvQXTj4bZnbEnCX2VCx3kIcffHho9wLxulyHazj1oZfJerrkPzShDxgACBCveCHOS3w7EaDQ0trStRAMMNSNeIDZ0adyxK50ned9gnTM803qR98hPjunqZRqfULjaftXvTz0TolaYLBc8vw1vL/+qwf+eihQ38IUap8dwRL2iHpPmjIeuh9rQrSevwPzIcjiMucqe0CQfd2ANV+WMgYTKj8H6ELGkKkaBNp2+ssOKP3Ypm9A+m9fJRDuw==",
            "cookies": "msession=a4bbcfec-0f2a-43bc-a5ea-f3fdc1a5e1fa.0e11e721796aacbdb59b9736a688b86cf39aaefb981cbb6fea18515c1ae65eeb; _gcl_au=1.1.1508531234.1768201022; AwinChannelCookie=direct; _ga=GA1.1.1813635619.1768201023; _clck=1qokr0g%5E2%5Eg2n%5E0%5E2203; ELQCOUNTRY=UA; mid=10999081059689176067; ELOQUA=GUID=5EA46063B73048F5B76C8D37B2B3AFF7; _parsely_session={%22sid%22:2%2C%22surl%22:%22https://www.morningstar.com/%22%2C%22sref%22:%22%22%2C%22sts%22:1768206186809%2C%22slts%22:1768201022640}; _parsely_visitor={%22id%22:%22pid=59ecd280-0c2e-42c9-a94f-d9ec58f85805%22%2C%22session_count%22:2%2C%22last_session_ts%22:1768206186809}; _rdt_uuid=1768201022814.e1e35a03-c242-415a-8300-f7b2e37207b7; _uetsid=e63bb750ef8311f0825edd21e88a6f83; _uetvid=e63bbd50ef8311f0a8944570aa26a990; _clsk=1d6qv3d%5E1768208242856%5E13%5E0%5Es.clarity.ms%2Fcollect; mbuddy=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXSyIsImtpZCI6IjE2NjYwMjExMjkifQ.eyJzZXNzaW9uIjoiYTRiYmNmZWMtMGYyYS00M2JjLWE1ZWEtZjNmZGMxYTVlMWZhLjBlMTFlNzIxNzk2YWFjYmRiNTliOTczNmE2ODhiODZjZjM5YWFlZmI5ODFjYmI2ZmVhMTg1MTVjMWFlNjVlZWIiLCJpYXQiOjE3NjgyMDgzMTIsImlzcyI6Imh0dHBzOi8vaW52ZXN0b3IubW9ybmluZ3N0YXIuY29tIiwiZXhwIjoxNzY4MjA4NjEyfQ.kjC1exd4Cem4XcDphYtNQf3v4fWCOTFFjh0eey4JuuXQEgNhNi93-lN4HimHr2eYGjjkhpMoC-zxHSp9NMlLZbIu31qk0Gqvo9J0HJmS0upSpw6_H24zck4fYRuh2Wjx4pziYq6hMcKwjRwy6rC6GxMDUjC7zL4WLZeYSqFjzFiAw0ZIUtQ6ezTl5zHIeGig2Hp1RGcp0uZ0uo5blJCSPKm1MC1edXLgX2_n0j-IG1HCstwATra5ykjczRk6AYdZttXDzU_yzcLybCq1_28dMIPcrNN5A_X1YMpF_4Rm4Zlu6nP-o4oJ9qpNZhsmlpu3_2xBV8mqZCYMlRiQbUO0PA; aws-waf-token=7c5d5961-2b31-4cc7-9626-6e16d90225c4:AAoAeM4+OrcBAAAA:D0uiQfufN3sfr8Q6w6hXgjvQXTj4bZnbEnCX2VCx3kIcffHho9wLxulyHazj1oZfJerrkPzShDxgACBCveCHOS3w7EaDQ0trStRAMMNSNeIDZ0adyxK50ned9gnTM803qR98hPjunqZRqfULjaftXvTz0TolaYLBc8vw1vL/+qwf+eihQ38IUap8dwRL2iHpPmjIeuh9rQrSevwPzIcjiMucqe0CQfd2ANV+WMgYTKj8H6ELGkKkaBNp2+ssOKP3Ypm9A+m9fJRDuw==; _ga_G8C0R44VCK=GS2.1.s1768206525$o2$g1$t1768208335$j60$l0$h0",
            "cookies": "msession=a4bbcfec-0f2a-43bc-a5ea-f3fdc1a5e1fa.0e11e721796aacbdb59b9736a688b86cf39aaefb981cbb6fea18515c1ae65eeb; _gcl_au=1.1.1508531234.1768201022; AwinChannelCookie=direct; _ga=GA1.1.1813635619.1768201023; _clck=1qokr0g%5E2%5Eg2n%5E0%5E2203; ELQCOUNTRY=UA; mid=10999081059689176067; ELOQUA=GUID=5EA46063B73048F5B76C8D37B2B3AFF7; optimizelyEndUserId=oeu1768211615066r0.7962949407999891; optimizelySession=1768211616083; _pn_tXu24TZv=eyJzdWIiOnsidWRyIjowLCJpZCI6InY1MkZSYnkyN2pJNFN1VTFrcFFqUnpqZ1lQWEtZcXNOIiwic3MiOi0xfSwibHVhIjoxNzY4MjExNjE2NDczfQ; _parsely_session={%22sid%22:3%2C%22surl%22:%22https://www.morningstar.com/news/pr-newswire/20260108da59736/ventyx-biosciences-investor-alert-kahn-swick-foti-llc-investigates-adequacy-of-price-and-process-in-proposed-sale-of-ventyx-biosciences-inc-vtyx%22%2C%22sref%22:%22https://www.morningstar.com/stocks/xnys/lly/news%22%2C%22sts%22:1768218568340%2C%22slts%22:1768206186809}; _parsely_visitor={%22id%22:%22pid=59ecd280-0c2e-42c9-a94f-d9ec58f85805%22%2C%22session_count%22:3%2C%22last_session_ts%22:1768218568340}; mbuddy=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXSyIsImtpZCI6IjE2NjYwMjExMjkifQ.eyJzZXNzaW9uIjoiYTRiYmNmZWMtMGYyYS00M2JjLWE1ZWEtZjNmZGMxYTVlMWZhLjBlMTFlNzIxNzk2YWFjYmRiNTliOTczNmE2ODhiODZjZjM5YWFlZmI5ODFjYmI2ZmVhMTg1MTVjMWFlNjVlZWIiLCJpYXQiOjE3NjgyMjExODIsImlzcyI6Imh0dHBzOi8vaW52ZXN0b3IubW9ybmluZ3N0YXIuY29tIiwiZXhwIjoxNzY4MjIxNDgyfQ.WT1zIZpxyt7RmaIi0vnCPOI9ziZeO3M86c6LhkDfvWQK5KahvWv1mhaPLwj9wv1nYskWm0vxP0J9CNxBZfSld20CXLqd4_U50EaRqxkIIokxODmU_sONnFHzKMN60WJ7S2L0LGW294zhLWXeqHaD6DetpRH1wi1vw5glj44DM6fZQyfSmRaih2Ub2pLHNeJJ4bwUhr-IEentojXvUjGLCTSqscaka62eXc86YAzC1bHPFqrimsDB86byMymQ4w7vmsOiAsX4RWVKKfvawqLeV95pRhSgURnulLJvwvC1ka44vtSlvzi8uqLvGaBzpE7lW_5_jQKOzaXY2le38JSfJA; _rdt_uuid=1768201022814.e1e35a03-c242-415a-8300-f7b2e37207b7; _ga_G8C0R44VCK=GS2.1.s1768218568$o4$g1$t1768221367$j58$l0$h0; _uetsid=e63bb750ef8311f0825edd21e88a6f83; _uetvid=e63bbd50ef8311f0a8944570aa26a990; _clsk=jb58kv%5E1768221370975%5E12%5E0%5Es.clarity.ms%2Fcollect; aws-waf-token=7c5d5961-2b31-4cc7-9626-6e16d90225c4:AAoAmXxXQwyCAAAA:E5PMV2F6ObwUHIZYixuanTJUA012uBKu5NtNzg97o2wC+/CkNt4InaSlHKee2jfI4Rwqze2Oc8I+pmiBvGaXSWRoVDDf5ZS8zYKs2LfBKrF2pTEMMu/xSs4p3MTcOb0vQphj6y1O1kuwUgLi18pa8P527gKHITjr/zh5g4pLq8s71Qpa+1wkhzonHhjiXHK6PpFUU7mop/puRE/ShlxKx9uj6Y2D7y1e9GsWwkTPtvuI8/u+ucREgYg9AdsVpZrhbjQHDBGWPVmLUA=="
        }

        self.start_urls_map = {
            "Clinical Trials": "https://www.clinicaltrialsarena.com/sector/services/clinical-trials",
            "Approvals": "https://www.clinicaltrialsarena.com/sector/approvals",
            "Operations": "https://www.clinicaltrialsarena.com/sector/operations",
            "Outsourced Services": "https://www.clinicaltrialsarena.com/sector/services/outsourced-services",
            "Supply Chain": "https://www.clinicaltrialsarena.com/sector/services/supply-chain",
            "Data Management": "https://www.clinicaltrialsarena.com/sector/data-management",
            "Medical Devices": "https://www.clinicaltrialsarena.com/sector/medical-devices",
        }

        self.impersonate_list = ['chrome', 'safari', 'firefox']
        self.impersonate = self.impersonate_list[0]
        self.proxy_flag = True
        self.proxies = {"http": "127.0.0.1:7890", "https": "127.0.0.1:7890"}
        self.browser_flag = False
        self.fetch_flag = True
        self.block_times = 0
        self.scrolling_stop_flag = False
        self.data_root = os.path.abspath("data")
        self.data_root = os.path.abspath(r"E:\data\clinicaltrialsarena")
        self.init_browser()

    def get_browser_path(self):
        browser_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        return browser_path

    def get_user_data_path(self):
        user_data_path = os.path.abspath(f"../data/cache/{self.redis_key}")
        return user_data_path

    def get_browser_port(self):
        def find_free_port():
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('', 0))
            port = sock.getsockname()[1]
            sock.close()
            return port

        port = 3333
       # port = find_free_port()
        return port

    def init_browser(self):
        # if not self.browser_flag:
        #     return
        co = ChromiumOptions()  # .headless(True)
        port = self.get_browser_port()
        logger.info(port)
        browser_path = self.get_browser_path()
        user_data_path = self.get_user_data_path()
        co.set_paths(browser_path=browser_path, user_data_path=user_data_path)
        co.set_local_port(port)
        co.set_argument("--remote-allow-origins", "*")
        co.set_argument("--disable-web-security")
        self.page = ChromiumPage(co)
        if self.fetch_flag:
            if not "finance.yahoo.com" in self.page.url:
                self.page.get(url=self.root_website)

    def find_cf_iframe_robust(self):
        logger.info("🔍 正在全量扫描节点特征...")
        return_obj = self.page.run_cdp("DOM.getFlattenedDocument", depth=-1, pierce=True)
        nodes = return_obj.get("nodes", [])
        # 方案 1：寻找带有 cloudflare 标志的 iframe
        for node in nodes:
            if node.get("nodeName") == "IFRAME":
                attrs = dict(zip(node.get("attributes", [])[::2], node.get("attributes", [])[1::2]))
                src = attrs.get("src", "")
                title = attrs.get("title", "")
                if "challenges.cloudflare.com" in src or "Cloudflare" in title:
                    logger.info(f"🎯 发现目标 Iframe! NodeId: {node['nodeId']}")
                    return node["nodeId"]
        return None

    def human_move(self, target_x, target_y):
        global mouse_state
        start_x, start_y = mouse_state["x"], mouse_state["y"]
        steps = 20
        for i in range(steps + 1):
            t = 1 - (1 - i / steps) ** 2
            x = start_x + (target_x - start_x) * t
            y = start_y + (target_y - start_y) * t
            self.page.run_cdp('Input.dispatchMouseEvent', type='mouseMoved', button="left", x=x, y=y, modifiers=0)
            time.sleep(0.01)
        mouse_state = {"x": target_x, "y": target_y}

    def click_cloudflare_turnstile_hardcore(self, iframe_nodeId):
        try:
            return_obj = self.page.run_cdp("DOM.getBoxModel", nodeId=iframe_nodeId)
        except Exception as error:
            # todo:假定通过了人机验证
            logger.error(error)
            return False
        box = return_obj.get("model", {}).get("content")
        iframe_left = box[0]
        iframe_top = box[1]

        # 针对 300x65 规格的 Turnstile，复选框中心点通常在 (35, 32)
        target_x = iframe_left + 35 + uniform(-2, 2)
        target_y = iframe_top + 32 + uniform(-2, 2)
        logger.info(iframe_nodeId)
        self.page.run_cdp("DOM.focus", nodeId=iframe_nodeId)
        time.sleep(0.2)
        self.human_move(target_x, target_y)
        time.sleep(0.3)
        logger.info(f"🚀 发送硬核点击事件到: ({target_x}, {target_y})")
        self.page.run_cdp('Input.dispatchMouseEvent', type='mousePressed', button="left", x=target_x, y=target_y,
                          clickCount=1)
        self.page.run_cdp('Input.dispatchMouseEvent', type='mouseReleased', button="left", x=target_x, y=target_y,
                          clickCount=1)

    def navigate_safely(self, url, referrer):
        self.page.run_cdp("DOM.enable")
        self.page.run_cdp("Page.enable")
        if not self.page.url == url:
            self.page.run_cdp("Page.navigate", url=url, referrer=referrer)
        time.sleep(2)
        start_time = int(time.time())
        nodeName = None
        iframe_nodeId = None
        for attempt in range(10):
            iframe_nodeId = self.find_cf_iframe_robust()
            if iframe_nodeId:
                break
            time.sleep(1)
        if iframe_nodeId:
            self.click_cloudflare_turnstile_hardcore(iframe_nodeId)
            logger.success("✅ 已点击验证码，请观察浏览器。")
            time.sleep(10)

    def click_forcely(self, selector):
        expression = '''
        click_element = document.querySelector('selector_value');

        // 检查元素是否存在
        if (click_element) {
          // 可选：将元素滚动到视图中央，确保它在屏幕上可见
          click_element.scrollIntoView({ behavior: 'smooth', block: 'center' });

          // 执行点击操作
          // 这会切换复选框的选中状态 (checked/unchecked)
          click_element.click();

          // 打印结果到控制台，方便确认
          console.log('复选框已被点击。当前状态:', click_element.checked ? '已选中' : '未选中');
        } else {
          // 如果没找到元素，给出错误提示
          console.error('错误：未能找到 ID 为 "click_element" 的元素。');
        }
                '''.replace("selector_value", selector)
        self.page.run_cdp("Runtime.evaluate", expression=expression, awaitPromise=False)

    def check_base_valid(self, html_content):
        return True
        # todo:div class issue-item_meta
        soup = bs4(html_content, 'html.parser')
        lis = soup.find_all('div', class_='issue-item_meta')
        if lis:
            return True
        return False
        return True

    def update_cookie_local(self):
        self.navigate_safely(url=self.root_website, referrer=self.root_website)
        cookie_str = self.page.cookies().as_str()
        with open("data/cookie/cookie.txt", "w") as f:
            f.write(cookie_str)

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def get_page_data(self, url, body=None):
        if self.browser_flag:
            self.navigate_safely(url=url, referrer=self.root_website)
            html_content = self.page.html
            return html_content
        cookie_file = os.path.abspath("data/cookie/cookie.txt")
        cookie_str = ""
        with open(cookie_file, "r") as f:
            cookie_str = f.read()
        headers = deepcopy(self.headers)
        headers['cookie'] = cookie_str
        if self.proxy_flag:
            if body:
                response = requests.post(url=url, headers=headers, json=body, proxies=self.proxies)
            else:
                response = requests.get(url=url, headers=headers, proxies=self.proxies)
        else:
            if body:
                response = requests.post(url=url, headers=headers, json=body, proxies=self.proxies)
            else:
                response = requests.get(url=url, headers=headers)
        status = response.status_code
        html_content = response.text
        if not status in [200, 201, 202, 203, 204, 205]:
            if status in [404]:
                # todo:产品找不到
                # todo:is_alive=0
                ...
                return html_content
            if status in [503, 429]:
                index = self.impersonate_list.index(self.impersonate)
                try:
                    self.impersonate = self.impersonate_list[index + 1]
                except IndexError:
                    self.impersonate = self.impersonate_list[0]
                # todo:重新请求一次?
                return self.get_base_page(url)
            logger.error(status)
            self.update_cookie_local()
            return None
        html_content = response.text
        # if not self.check_base_valid(html_content):
        #     return self.get_base_page(url)
        return html_content

    def location_reload(self):
        try:
            expression = '''location.reload(true)'''
            self.page.run_cdp("Runtime.evaluate", expression=expression, awaitPromise=True)
        except Exception as error:
            logger.error(error)

    def clear_browser(self):
        try:
            self.page.run_cdp('Network.clearBrowserCookies')
            self.page.run_cdp('Network.clearBrowserCache')
        except Exception as error:
            logger.error(error)

    def update_cookies(self):
        try:  # todo:4.1.0.17
            self.cookie_str = self.page.cookies().as_str()
        except Exception as error:
            logger.error(error)

    def refresh_cookie(self):
        self.clear_browser()
        self.location_reload()
        self.update_cookies()

    def close_browser(self):
        try:
            # todo:清除cookies和缓存
            self.clear_browser()
            self.block_times = 0
            time.sleep(1)
            # todo:self.page.quit()
            self.page.close()
        except Exception as error:
            logger.error(error)
            logger.warning("休息五分钟")
            time.sleep(300)

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def fetch_html_data(self, html_url, method='GET', body=None):
        body_string="null"
        if body:
            body_string = urlencode(body)
        if body:
            expression = \
            r'''(function(){return (async () => {
                delete window.result;
                const response = await fetch("html_url", {
                     "headers": {
                     "accept": "application/json",
                     "accept-language": "zh-CN,zh;q=0.9",
                     "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
                     "sec-ch-ua": "\"Google Chrome\";v=\"143\", \"Chromium\";v=\"143\", \"Not A(Brand\";v=\"24\"",
                     "sec-ch-ua-mobile": "?0",
                     "sec-ch-ua-platform": "\"Windows\"",
                     "sec-fetch-dest": "empty",
                     "sec-fetch-mode": "cors",
                     "sec-fetch-site": "same-origin",
                 },
                "referrer": "html_url",
                "body": "body_string",
                "method": "method_value",
                "mode": "cors",
                "credentials": "include"});
                const data = await response.text();
                window.result=data;
                return data;})();})()'''.replace("html_url", html_url).replace("body_string",body_string).replace("method_value",method)
        else:
            expression = \
                r'''(function(){return (async () => {
                    delete window.result;
                    const response = await fetch("html_url", {
                         "headers": {
                         "accept": "application/json",
                         "accept-language": "zh-CN,zh;q=0.9",
                         "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
                         "sec-ch-ua": "\"Google Chrome\";v=\"143\", \"Chromium\";v=\"143\", \"Not A(Brand\";v=\"24\"",
                         "sec-ch-ua-mobile": "?0",
                         "sec-ch-ua-platform": "\"Windows\"",
                         "sec-fetch-dest": "empty",
                         "sec-fetch-mode": "cors",
                         "sec-fetch-site": "same-origin",
                     },
                    "referrer": "html_url",
                    "body": null,
                    "method": "method_value",
                    "mode": "cors",
                    "credentials": "include"});
                    const data = await response.text();
                    window.result=data;
                    return data;})();})()'''.replace("html_url", html_url).replace("body_string", body_string).replace(
                    "method_value", method)

        # print(expression)
        self.page.run_cdp("Runtime.evaluate", expression=expression, awaitPromise=True)
        expression = '''window.result'''
        result_obj = self.page.run_cdp("Runtime.evaluate", expression=expression, awaitPromise=True)
        type_ = result_obj.get("result", {}).get("type")
        if type_ == "undefined":
            logger.error("undefined")
            '''
            (function(){return (async () => {
                delete window.result;
                const response = await fetch("https://finance.yahoo.com/news/c-o-r-r-e-214000221.html", {
                     "headers": {
                     "accept": "application/json",
                     "accept-language": "zh-CN,zh;q=0.9",
                     "content-type": "application/json",
                     "sec-ch-ua": "\"Google Chrome\";v=\"143\", \"Chromium\";v=\"143\", \"Not A(Brand\";v=\"24\"",
                     "sec-ch-ua-mobile": "?0",
                     "sec-ch-ua-platform": "\"Windows\"",
                     "sec-fetch-dest": "empty",
                     "sec-fetch-mode": "cors",
                     "sec-fetch-site": "same-origin",
                 },
                "referrer": "https://finance.yahoo.com/news/c-o-r-r-e-214000221.html",
                "body": null,
                "method": "GET",
                "mode": "cors",
                "credentials": "include"});
                const data = await response.text();
                window.result=data;
                return data;})();})()
            '''
            self.location_reload()
            raise Exception
        text_data = result_obj.get("result", {}).get("value")
        return text_data

    def parse_base_page(self, html_content, **kwargs):
        json_data = list()
        data_list = list()
        try:
            json_data = json.loads(html_content)
        except Exception as error:
            logger.error(error)

        if json_data:
            groupid = json_data.get('data', {}).get('journal', {}).get('issueGroup', {}).get('id')
            issues = json_data.get('data', {}).get('journal', {}).get('issueGroup', {}).get('issues')
            for issue in issues:
                data_dict = dict()
                link = issue.get('link')
                data_dict['groupid'] = groupid
                data_dict['issue_link'] = self.root_website + link
                data_list.append(deepcopy(data_dict))
        else:
            soup = bs4(html_content, 'html.parser')
            o_div = soup.find('div', attrs={'id': 'issuesd2020'})
            if not o_div:
                o_div = soup.find('div', attrs={'id': 'issuesy2026'})
                if not o_div:
                    o_div = soup.find('div', attrs={'id': 'issuesy2025'})
                    if not o_div:
                        o_div = soup.find('div', attrs={'id': 'issuesy2024'})
                        if not o_div:
                            o_div = soup.find('div', attrs={'id': 'issuesy2023'})
                            if not o_div:
                                o_div = soup.find('div', attrs={'id': 'issuesy2022'})
                                if not o_div:
                                    o_div = soup.find('div', attrs={'id': 'issuesy2021'})
                                    if not o_div:
                                        o_div = soup.find('div', attrs={'id': 'issuesy2020'})
            if o_div:
                all_direct_i_divs = o_div.find_all(recursive=False)
                l = len(all_direct_i_divs)
                if l >= 1:
                    current_i_div = all_direct_i_divs[0]
                    groupid = current_i_div['data-groupid']
                    i_lis = current_i_div.find_all('li')
                    data_dict = dict()
                    for i_li in i_lis:
                        data_dict['groupid'] = groupid
                        link = i_li.find('a')['href']
                        data_dict['issue_link'] = self.root_website + link
                        data_list.append(deepcopy(data_dict))
        return deepcopy(data_list)

    def extract_next_page_href(self, page_num, page_url, page_content):
        next_page_href = ""
        if not self.check_base_valid(html_content=page_content):
            return next_page_href

        soup = bs4(page_content, 'html.parser')
        # todo:考虑特殊性情况y2026 |y2025 |y2024 |y2023 |y2022 | y2021 | y2020
        target_ids = [
            "issuesd2020",
            "issuesy2026",
            "issuesy2025",
            "issuesy2024",
            "issuesy2023",
            "issuesy2022",
            "issuesy2021",
            "issuesy2020"
        ]

        all_direct_i_divs = []
        for issue_id in target_ids:
            logger.info(f"正在查找 ID 为 '{issue_id}' 的父级 div...")
            # 4. 查找当前ID对应的父级 div
            parent_div = soup.find('div', id=issue_id)
            # 5. 健壮性检查：确保找到了该元素
            if parent_div:
                logger.info(f"  -> 成功找到父级 div。")
                # 6. 提取该父级 div 的所有直接子节点
                direct_children = parent_div.find_all(recursive=False)
                # 7. 【关键修改】将获取到的子节点列表追加到总数组中
                # extend() 方法会将 direct_children 列表中的每个元素逐个添加到 all_children_array
                all_direct_i_divs.extend(direct_children)
                logger.info(
                    f"  -> 找到 {len(direct_children)} 个直接子节点，并已添加到总数组中。当前总数: {len(all_direct_i_divs)}")
            else:
                # 如果没有找到，打印警告信息
                logger.debug(f"  -> 警告：未能找到 ID 为 '{issue_id}' 的元素，已跳过。")

        l = len(all_direct_i_divs)
        if l >= page_num + 1:
            current_i_div = all_direct_i_divs[page_num]
            pbContext = widgetid = ""
            groupid = current_i_div['data-groupid']
            meta = soup.find(name="meta", attrs={'name': 'pbContext'})
            if meta:
                pbContext = meta['content']
            widgetid_div = soup.find(name="div", attrs={'data-loadtype': 'ajax'})
            if widgetid_div:
                widgetid = widgetid_div['data-widgetid']
            if groupid and pbContext and widgetid:
                base_url = "https://www.thelancet.com/pb/widgets/loi/content"
                params = {
                    "widgetId": widgetid,
                    "pbContext": pbContext,
                    "id": groupid,
                }
                query_string = urlencode(params, safe='')
                next_page_href = f"{base_url}?{query_string}"
        return next_page_href

    def get_fileds_from_table(self, task_table, fields):
        '''
        ods_fic_pharos_nih_m_i->pharos_hgnc_gene(键去重)
        '''
        fields_str = ",".join(fields)
        sql = f"""
        select {fields_str} from fic_ods.{task_table} where source_url like '%fda%/label/%'
        """

        for i in range(3):
            try:
                conn.ping(reconnect=True)
                cursor.execute(sql)
                results = cursor.fetchall()
                conn.commit()
                logger.success("mysql执行成功!")
                return results
            except Exception as error:
                logger.error(error)
                logger.error("*" * 100)
                logger.warning(sql)

    def check_page_valid(self, html_content):
        try:
            json.loads(html_content)
            return True
        except Exception as error:
            logger.error(error)
            return False

    def handle_task_one(self):

        def check_page_valid(html_content):
            if "There has been a critical error on this website" in html_content:
                return False
            return True

        def parse_search(html_content, **kwargs):
            data_list = list()
            try:
                json_data = json.loads(html_content)
            except Exception as error:
                logger.error(error)
            soup = bs4(html_content, 'html.parser')
            div_tag = soup.find(name="div", attrs={'id': 'load_more_posts'})
            # print(div_tag)
            if div_tag:
                section_tags = div_tag.find_all(name="section")
                for section_tag in section_tags:
                    # todo:logger.debug(section_tag)
                    article_tags = section_tag.find_all(name="article")
                    for article_tag in article_tags:
                        h3_tag = article_tag.find(name="h3")
                        if h3_tag:
                            a_tag = article_tag.find(name="h3").find(name="a")
                            if a_tag:
                                data_dict = dict()
                                article_link = a_tag['href']
                                article_title = a_tag.get_text(strip=True)
                                data_dict['article_link'] = article_link
                                data_dict['article_title'] = article_title
                                data_list.append(deepcopy(data_dict))
            else:
                section_tags = soup.find_all(name="section")
                for section_tag in section_tags:
                    # todo:logger.debug(section_tag)
                    article_tags = section_tag.find_all(name="article")
                    for article_tag in article_tags:
                        h3_tag = article_tag.find(name="h3")
                        if h3_tag:
                            a_tag = article_tag.find(name="h3").find(name="a")
                            if a_tag:
                                data_dict = dict()
                                article_link = a_tag['href']
                                article_title = a_tag.get_text(strip=True)
                                data_dict['article_link'] = article_link
                                data_dict['article_title'] = article_title
                                data_list.append(deepcopy(data_dict))
            return deepcopy(data_list)

        def extract_next_page_href(page_num, page_url, page_content):
            try:
                json_data = json.loads(page_content)
            except Exception as error:
                json_data = {"more":True}
            more=json_data.get("more")
            if more:
                next_page_href = "https://www.clinicaltrialsarena.com/wp-admin/admin-ajax.php"
            else:
                next_page_href = ""
            return next_page_href

        def extract_body_values(html_content):
            soup = bs4(html_content, 'html.parser')

            script_tags = soup.find_all('script')  # 如果页面有多个 script，可能需要更精确的定位
            for script_tag in script_tags:
                # print(script_tag)
                script_content = script_tag.string
                if not script_content:
                    continue
                if not "my_category_show_more" in script_content:
                    continue
                pattern = r"var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(['\"](.*?)['\"]|(\d+)|true|false|\[[^\]]*\]);?"
                variables = {}
                matches = re.finditer(pattern, script_content)
                for match in matches:
                    var_name = match.group(1)
                    # group(3) 是字符串值（带引号内的内容），group(4) 是整数值
                    if match.group(3) is not None:
                        value = match.group(3)
                    elif match.group(4) is not None:
                        value = int(match.group(4))
                    elif match.group(2) == 'true':
                        value = True
                    elif match.group(2) == 'false':
                        value = False
                    elif match.group(2).startswith('['):
                        # 这里简单保留为字符串，你也可以 ast.literal_eval 转成 list
                        value = match.group(2)
                    else:
                        value = match.group(2)
                    variables[var_name] = value
                return deepcopy(variables)

        total_data_list = list()
        for label, start_url in self.start_urls_map.items():
            current_task_fold = os.path.join(self.data_root, "search", label, "html")
            if not os.path.exists(current_task_fold):
                os.makedirs(current_task_fold)

            current_page = 1
            unique_id = f"{label}_{current_page}"
            html_file_path = os.path.join(current_task_fold, f"{unique_id}.html")

            print(label,start_url)

            current_page_url = start_url
            if not os.path.exists(html_file_path):
                for i in range(3):
                    if self.fetch_flag:
                        html_content = self.fetch_html_data(html_url=current_page_url)
                    else:
                        html_content = self.get_page_data(url=current_page_url)
                    if check_page_valid(html_content):
                        self.block_times = 0
                        with open(html_file_path, "w+", encoding='utf-8') as f:
                            f.write(html_content)
                        break
                    else:
                        logger.debug("try again")
                        logger.error(len(html_content))
                        self.block_times += 1
                        if "Just a moment..." in html_content or "Enable JavaScript and cookies to continue" in html_content:
                            self.update_cookie_local()
                if self.block_times >= 3:
                    input("需要人工干预")
            else:
                with open(html_file_path, "r", encoding='utf-8') as f:
                    html_content = f.read()

            meta = {

            }

            data_list = parse_search(html_content, **meta)

            for data_dict in data_list:
                total_data_list.append(data_dict)

            first_html_content = html_content
            first_page_url = current_page_url = start_url

            '''
            offset = 31
            nonce = "e6583a3725"
            taxonomy = "sector"  # todo:固定
            term_id = 203
            post_not_ids = [232445, 230538, 229363, 228795, 228699, 228008, 224959, 223338, 215083, 212641, 199154,
                            197126,
                            196194, 191883, 178886, 178723, 177276, 174181, 174085, 173460, 172761, 172639, 172642,
                            172615,
                            172415, 172335, 172305, 172259, 172099, 170481, 170403, 169282, 168647, 167646, 166504,
                            166232,
                            165676, 165377]
            '''

            json_data = extract_body_values(html_content)
            print(json_data)
            '''
            {'my_report_field_offset': '31',
             'my_report_field_nonce': '738074c940',
             'my_report_ajax_url': 'https://www.clinicaltrialsarena.com/wp-admin/admin-ajax.php',
             'taxonomy': 'sector', 
             'term_id': '203', 
             'post_ids': '[248080,248075,247998,248001,247942,247938,247902,247896,247773,247707,247697,247618,247613,247553,247536,247467,247458,247385,247378,247239,247236,247154,247140,247052,247043,246990,246981,246902,246896,246843,246836,246791,246781,246738,246724,246713,246690,246680]',
             'my_report_more': True}
            '''
            offset = int(json_data["my_report_field_offset"])
            nonce=json_data['my_report_field_nonce']
            term_id=json_data['term_id']
            taxonomy=json_data['taxonomy']
            post_not_ids=json_data['post_ids']
            my_report_more=json_data['my_report_more']
            if not my_report_more:
                continue
            first_body = {
                "action": "my_category_show_more",
                "offset": offset,
                "nonce": nonce,
                "taxonomy": taxonomy,
                "term_id": term_id,  # todo:term_id不一样
                "post_not_ids": post_not_ids
            }
            offset-=9
            while True:
                next_page_href = extract_next_page_href(page_num=current_page, page_url=first_page_url,
                                                        page_content=html_content)
                if not next_page_href:
                    logger.debug("no next page!")
                    break
                if "https:" in next_page_href:
                    next_page_link = next_page_href
                else:
                    next_page_link = start_url + next_page_href
                current_page = current_page + 1
                current_page_url = next_page_link
                offset += 9
                html_file_path = os.path.join(current_task_fold, f"{unique_id}_{current_page}.html")
                logger.debug(current_page_url)
                logger.debug(html_file_path)
                current_body = deepcopy(first_body)
                current_body['offset'] = offset
                if not os.path.exists(html_file_path):
                    for i in range(3):
                        if self.fetch_flag:
                            html_content = self.fetch_html_data(html_url=current_page_url, method="POST",
                                                                body=deepcopy(current_body))
                        else:
                            html_content = self.get_page_data(url=current_page_url, body=deepcopy(current_body))
                        if check_page_valid(html_content):
                            with open(html_file_path, "w", encoding='utf-8') as f:
                                f.write(html_content)
                                break
                        else:
                            logger.debug("try again")
                            logger.error(len(html_content))
                            self.block_times += 1
                            if "Just a moment..." in html_content or "Enable JavaScript and cookies to continue" in html_content:
                                self.update_cookie_local()
                    if self.block_times >= 3:
                        input()
                else:
                    with open(html_file_path, "r", encoding='utf-8') as f:
                        html_content = f.read()

                meta = {

                }

                data_list = parse_search(html_content, **meta)
                for data_dict in data_list:
                    total_data_list.append(data_dict)

        input()

        excel_file_path = os.path.join(self.data_root, "search_total.xlsx")
        pd.DataFrame(deepcopy(total_data_list)).to_excel(excel_file_path, index=False)

    def handle_task_two(self):
        # '''
        # CREATE TABLE ods_fic_morningstar_news_article(
        #             company_name TEXT,
        #             stock_code VARCHAR(10),
        #             official_website TEXT,
        #             source TEXT,
        #             article_title TEXT,
        #             published_time TEXT,
        #             author TEXT,
        #             article_content TEXT
        # ) ENGINE=MyISAM DEFAULT CHARSET=utf8mb4;
        #
        # "公司页：公司名称，股票代码，官网地址，来源(取网址www后的第一个单词，举例该来源为morningstar)
        # news页：标题、发布日期、作者、正文"
        # ...

        # todo:html下拉，监听接口
        # todo:https://finance.yahoo.com/quote/LLY/latest-news/
        # todo:https://finance.yahoo.com/quote/LLY/earnings-calls/
        # todo:https://finance.yahoo.com/quote/LLY/press-releases/
        # todo:https://finance.yahoo.com/quote/LLY/sec-filing/

        def check_page_valid(html_content):
            if not "body" in html_content:
                return False
            return True

        def parse_quote(html_content):
            if "tab-latest-news" in html_content and "tab-earnings-calls" in html_content and "tab-press-releases" in html_content and "tab-sec-filing" in html_content:
                return 1
            else:
                return 0

        source_excel_file = os.path.join(self.data_root, "search_total.xlsx")
        df = pd.read_excel(source_excel_file)
        current_task_fold = os.path.join(self.data_root, "quote", "html")
        if not os.path.exists(current_task_fold):
            os.makedirs(current_task_fold)
        df.drop_duplicates(subset=['symbol'], inplace=True)  # todo:股票代码？
        df = df[df['score'] != 0]  # todo:去重score为0的记录
        need_to_crawl_list = list()
        for index, row in df.iterrows():
            symbol = row['symbol']
            news_url = f"{self.root_website}/quote/{symbol}/news"
            if isinstance(symbol, float):
                need_to_crawl_list.append(0)
                continue
            unique_id = symbol
            html_file_path = os.path.join(current_task_fold, f"{unique_id}.html")
            if not os.path.exists(html_file_path):
                if self.fetch_flag:
                    html_content = self.fetch_html_data(html_url=news_url)
                else:
                    html_content = self.get_base_page(url=news_url)
                if check_page_valid(html_content):
                    self.block_times = 0
                    with open(html_file_path, "w", encoding='utf-8') as f:
                        f.write(html_content)
                else:
                    logger.error(html_content)
                    logger.error(len(html_content))
                    self.block_times += 1
                    if self.block_times >= 10:
                        logger.error("help me")
                        input()
                    self.handle_task_two()
            else:
                with open(html_file_path, "r", encoding='utf-8') as f:
                    html_content = f.read()
            need_to_crawl = parse_quote(html_content)
            need_to_crawl_list.append(need_to_crawl)

        df['need_to_crawl'] = need_to_crawl_list
        excel_file_path = os.path.join(self.data_root, "quote_total.xlsx")
        df.to_excel(excel_file_path, index=False)

    def handle_task_three(self):
        def check_page_valid(html_content):
            if not "body" in html_content:
                return False
            return True

        def parse_news_list(html_content, page_mode):
            soup = bs4(html_content, "html.parser")
            data_list = list()
            if page_mode in ['sec-filing']:
                divs = soup.find_all("div", {"class": "sec-story-container"})
                if divs:
                    for div_tag in divs:
                        data_dict = dict()
                        a_tag = div_tag.find("a")
                        if a_tag:
                            detail_link = a_tag.get("href").strip()
                            if not "https:" in detail_link:
                                detail_link = self.root_website + a_tag.get("href").strip()
                            detail_title = ""
                            i_div = a_tag.find("div")
                            if i_div:
                                h3_tag = i_div.find("h3")
                                if h3_tag:
                                    detail_title = h3_tag.text.strip()
                            data_dict['page_mode'] = page_mode
                            data_dict["detail_link"] = detail_link
                            data_dict["detail_title"] = detail_title
                            data_list.append(deepcopy(data_dict))
            if page_mode in ['earnings-calls', 'latest-news', 'press-releases']:
                lis = soup.find_all("li", class_="stream-item")
                for li_tag in lis:
                    data_dict = dict()
                    section_tag = li_tag.find("section", {"role": "article"})
                    if section_tag:
                        a_tag = section_tag.find("a")
                        if a_tag:
                            detail_link = a_tag.get("href").strip()
                            if not "https:" in detail_link:
                                detail_link = self.root_website + a_tag.get("href").strip()
                            detail_title = a_tag.get("title")
                            if not detail_title:
                                h3_tag = a_tag.find("h3")
                                if h3_tag:
                                    detail_title = h3_tag.text.strip()
                            data_dict['page_mode'] = page_mode
                            data_dict["detail_link"] = detail_link
                            data_dict["detail_title"] = detail_title
                            data_list.append(deepcopy(data_dict))
            return deepcopy(data_list)

        def parse_news_list_json(html_content, page_mode):
            json_data = json.loads(html_content)
            data_list = list()
            stream_list = json_data.get("data", {}).get("tickerStream", {}).get("stream", [])
            if stream_list:
                for stream_dict in stream_list:
                    content_dict = stream_dict.get("content", {})
                    if content_dict:
                        detail_title = content_dict.get("title")
                        detail_link = content_dict.get("canonicalUrl", {}).get("url")
                        if detail_link:
                            data_dict = dict()
                            data_dict['page_mode'] = page_mode
                            data_dict["detail_link"] = detail_link
                            data_dict["detail_title"] = detail_title
                            data_list.append(deepcopy(data_dict))
            return deepcopy(data_list)

        def extract_remainingCount(html_content):
            def find_ncp_script(tag):
                if tag.name == 'script' and tag.has_attr('data-url'):
                    data_url = tag['data-url']
                    if not "queryRef=featureBarNeo" in data_url:
                        return data_url.startswith('/xhr/ncp?')
                return False

            soup = bs4(html_content, "html.parser")
            '''
            <script type="application/json" data-sveltekit-fetched data-url="/xhr/ncp?location=US&amp;queryRef=pressRelease&amp;serviceKey=ncp_fin&amp;listName=SSL-press-releases&amp;lang=en-US&amp;region=US" data-hash="nqmpx2" data-ttl="120">
                {
                    "status": 200,
                    "statusText": "OK",
                    "headers": {
                        "content-type": "application/json"
                    },
                    "body": "{\"data\":{\"tickerStream\":{\"pagination\":{\"requestedCount\":20,\"contentOverrides\":{\"03077615-809f-3faf-8976-347fc9b0a4d3\":{\"list\":\"ee9a71c0-d3f8-11e9-aff7-e24e68c3a35b\"}},\"remainingCount\":1,\"uuids\":\"03077615-809f-3faf-8976-347fc9b0a4d3:STORY\"},\"nextPage\":true,\"stream\":[{\"id\":\"437acf32-583b-3e19-8517-b569ea6d3e02\",\"content\":{\"id\":\"437acf32-583b-3e19-8517-b569ea6d3e02\",\"contentType\":\"STORY\",\"title\":\"BUSINESS PERFORMANCE METRICS FOR THE SIX MONTHS ENDED 31 DECEMBER 2025\",\"description\":\"\",\"summary\":\"Sasol has published its business performance metrics for the six months ended 31 December 2025 on the Company's website at www.sasol.com, under the Investor Centre section: https://www.sasol.com/investor-centre/financial-results.\",\"pubDate\":\"2026-01-22T07:27:00Z\",\"displayTime\":\"2026-01-22T07:27:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/fb3aef6d067dbfd9ab0f34b7f60aeb66\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/iGuZlZN.Qm8vU_ouo.B65g--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/fb3aef6d067dbfd9ab0f34b7f60aeb66\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/QWDBHEuEpUw.1xy_Xgn0BQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/fb3aef6d067dbfd9ab0f34b7f60aeb66\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/OKhTY_QQnuhDhm4n5BWRuw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/fb3aef6d067dbfd9ab0f34b7f60aeb66\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/business-performance-metrics-six-months-072700552.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/business-performance-metrics-six-months-072700552.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"7b44bc95-b721-351f-8758-5429d74ab5b5\",\"content\":{\"id\":\"7b44bc95-b721-351f-8758-5429d74ab5b5\",\"contentType\":\"STORY\",\"title\":\"CHANGES TO SASOL LIMITED BOARD OF DIRECTORS\",\"description\":\"\",\"summary\":\"In compliance with para 3.59 of the JSE Listings Requirements and para 6.39 of the JSE Debt and Specialist Securities Listings Requirements, Sasol is pleased to announce the appointment of Mr Rhidwaan Gasant as independent non-executive director with effect from 1 February 2026. Mr Gasant satisfies the independence requirements for directors under applicable requirements in South Africa and the United States.\",\"pubDate\":\"2026-01-21T15:01:00Z\",\"displayTime\":\"2026-01-21T15:01:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/ef063e08d752d21b3c118e442bd2b0a3\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/Kfio_tlRFtOohcoKknyF1w--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/ef063e08d752d21b3c118e442bd2b0a3\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/2MBUiPYXgctgMv2oXJAngw--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/ef063e08d752d21b3c118e442bd2b0a3\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/TvV05dnjvkHbr56ovQV3Yw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/ef063e08d752d21b3c118e442bd2b0a3\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/changes-sasol-limited-board-directors-150100417.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/changes-sasol-limited-board-directors-150100417.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"48aed0b5-c26b-3de8-aab5-b9a03cf25d89\",\"content\":{\"id\":\"48aed0b5-c26b-3de8-aab5-b9a03cf25d89\",\"contentType\":\"STORY\",\"title\":\"Mozambique Petroleum Industry Report 2025, Profiles of ExxonMobil, Eni, TotalEnergies, Sasol, Puma, Galp, Petromac, and Vivo Energy\",\"description\":\"\",\"summary\":\"Discover insights into Mozambique's dynamic petroleum and gas sector with this detailed report, highlighting oil and gas exploration, production, and key players such as ExxonMobil, Eni, and Sasol. Despite challenges from insurgencies and economic factors, Mozambique holds the third-largest proven natural gas reserves in Africa, promising to enhance its status as a leading LNG exporter. Explore trends like LPG growth and the outlook for substantial economic gains by 2040 with burgeoning infrastr\",\"pubDate\":\"2025-12-23T11:55:00Z\",\"displayTime\":\"2025-12-23T11:55:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"originalWidth\":480,\"originalHeight\":58,\"caption\":\"\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/HP.E8HUfnyGeLtMAKwLgAQ--~B/aD01ODt3PTQ4MDthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":480,\"height\":58,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/ZNrcJSAuKNaLJIrDPv826A--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/9Pet2Q91O7OSjF5T5Rd0UA--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"GlobeNewswire\",\"url\":\"https://www.globenewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/mozambique-petroleum-industry-report-2025-115500955.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/mozambique-petroleum-industry-report-2025-115500955.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"622db0a1-cde5-3d91-9bfd-44cce91cd193\",\"content\":{\"id\":\"622db0a1-cde5-3d91-9bfd-44cce91cd193\",\"contentType\":\"STORY\",\"title\":\"RESULTS OF THE ANNUAL GENERAL MEETING OF SASOL LIMITED HELD ON 14 NOVEMBER 2025\",\"description\":\"\",\"summary\":\"Sasol shareholders are hereby advised of the results of the business conducted at Sasol's annual general meeting held on 14 November 2025.\",\"pubDate\":\"2025-11-17T08:36:00Z\",\"displayTime\":\"2025-11-17T08:36:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/a4473ff2111330647dcf9e44d2e73223\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/FiZuXP.mMWf7lVJnJy5M2w--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/a4473ff2111330647dcf9e44d2e73223\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/j1t65Pak7e0RolSnZ.RvKQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/a4473ff2111330647dcf9e44d2e73223\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/4hK0OBx051X38c4DAcd3GA--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/a4473ff2111330647dcf9e44d2e73223\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/results-annual-general-meeting-sasol-083600151.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/results-annual-general-meeting-sasol-083600151.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"5e74ef57-4a37-3011-aaf4-9c6d89fcec04\",\"content\":{\"id\":\"5e74ef57-4a37-3011-aaf4-9c6d89fcec04\",\"contentType\":\"STORY\",\"title\":\"Nitrogenous Fertilizer Market Size and Companies Analysis 2025- 2034\",\"description\":\"\",\"summary\":\"According to Towards Chemical and Materials, the global nitrogenous fertilizer market size is calculated at USD 135.65 billion in 2025 and is expected to surpass around USD 224.55 billion by 2034, growing at a compound annual growth rate (CAGR) of 5.76% over the forecast period 2025 to 2034. the Key companies profiled are Kynoch Fertilizer; Sorfert; Bunge Ltd.; Nutrien Ltd.; Yara; Omnia Holdings Limited; Sasol; Aquasol Nutri; TriomfSA; Rolfes Agri (Pty) Ltd.; OCI Nitrogen; ICL Fertilizers; Euroc\",\"pubDate\":\"2025-11-03T18:43:00Z\",\"displayTime\":\"2025-11-03T18:43:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/globenewswire.com/47160fa420d06f24420d9a27698245a7\",\"originalWidth\":1667,\"originalHeight\":1667,\"caption\":\"\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/hdxZCkfUK4GBULpLUEY2iA--~B/aD0xNjY3O3c9MTY2NzthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/47160fa420d06f24420d9a27698245a7\",\"width\":1667,\"height\":1667,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/uaTBgtDtKgFjrrh98sJyJQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/47160fa420d06f24420d9a27698245a7\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/.M9NlnVz_ONRwWOcRoFFRA--~B/Zmk9c3RyaW07aD0yNTI7cT04MDt3PTMzNjthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/47160fa420d06f24420d9a27698245a7\",\"width\":336,\"height\":252,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"GlobeNewswire\",\"url\":\"https://www.globenewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/nitrogenous-fertilizer-market-size-companies-184300591.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/nitrogenous-fertilizer-market-size-companies-184300591.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"95476db7-ec01-3029-abcb-7d576920bec7\",\"content\":{\"id\":\"95476db7-ec01-3029-abcb-7d576920bec7\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: BUSINESS PERFORMANCE METRICS FOR THE THREE MONTHS ENDED 30 SEPTEMBER 2025\",\"description\":\"\",\"summary\":\"Sasol has published its business performance metrics for the three months ended 30 September 2025 on the Company´s website at www.sasol.com, under the Investor Centre section: https://www.sasol.com/investor-centre/financial-results.\",\"pubDate\":\"2025-10-23T06:33:00Z\",\"displayTime\":\"2025-10-23T06:33:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/9c45bca91476af7c500a6d74c672914a\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/mhyiZJsXi2MvCUKJVG6XzQ--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/9c45bca91476af7c500a6d74c672914a\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/L.WJCntLpXh5twEmKB3XgA--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/9c45bca91476af7c500a6d74c672914a\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/VfQXTO_e_hRaHI4s71wlJg--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/9c45bca91476af7c500a6d74c672914a\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-business-performance-metrics-063300832.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-business-performance-metrics-063300832.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"4a917116-3a6d-35b8-9182-417c051a806a\",\"content\":{\"id\":\"4a917116-3a6d-35b8-9182-417c051a806a\",\"contentType\":\"STORY\",\"title\":\"NOTICE OF THE ANNUAL GENERAL MEETING OF SASOL LIMITED\",\"description\":\"\",\"summary\":\"Notice is hereby given that Sasol's Annual General Meeting (AGM) will be held electronically via Sasol's electronic meeting platform at 09:00 on Friday, 14 November 2025, to transact the business stated in the notice of AGM. The information pertaining to the AGM is as follows:\",\"pubDate\":\"2025-10-16T06:03:00Z\",\"displayTime\":\"2025-10-16T06:03:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/add840d47bd8bbba55ecb61d1cca58e7\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/5_6Pvx1etwqCtuuit5KwCg--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/add840d47bd8bbba55ecb61d1cca58e7\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/_XLAOPhCDx8JD8GlJYW5KA--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/add840d47bd8bbba55ecb61d1cca58e7\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/Pelq.jPSTT7pm9e7MqTSVQ--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/add840d47bd8bbba55ecb61d1cca58e7\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/notice-annual-general-meeting-sasol-060300716.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/notice-annual-general-meeting-sasol-060300716.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"baea358f-7347-3891-b7cb-4566dbad2c20\",\"content\":{\"id\":\"baea358f-7347-3891-b7cb-4566dbad2c20\",\"contentType\":\"STORY\",\"title\":\"Sasol International Chemicals Commercializes First Insect Oil-Based, Nonionic Surfactant for Care Chemicals Markets\",\"description\":\"\",\"summary\":\"HOUSTON, October 07, 2025--Sasol International Chemicals, a business of Sasol Ltd. (JSE: SOL; NYSE: SSL) announced the launch and commercialization of a bio-circular, palm and deforestation-free surfactant derived from insect oils available under the trade name LIVINEX IO 7.\",\"pubDate\":\"2025-10-07T16:50:00Z\",\"displayTime\":\"2025-10-07T16:50:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/business-wire.com/ddca228956aec5818243b6dc891cb101\",\"originalWidth\":480,\"originalHeight\":466,\"caption\":\"\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/ajF.afvLzFnoEBWm5.dEKA--~B/aD00NjY7dz00ODA7YXBwaWQ9eXRhY2h5b24-/https://media.zenfs.com/en/business-wire.com/ddca228956aec5818243b6dc891cb101\",\"width\":480,\"height\":466,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/5LZssNzoOMqXNSd35gZ7BQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/ddca228956aec5818243b6dc891cb101\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/HVbaEkUcxVhk8Sn3JiM3sQ--~B/Zmk9c3RyaW07aD0yNTI7cT04MDt3PTMzNjthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/ddca228956aec5818243b6dc891cb101\",\"width\":336,\"height\":252,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"Business Wire\",\"url\":\"http://www.businesswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-international-chemicals-commercializes-first-165000786.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-international-chemicals-commercializes-first-165000786.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"aad02a95-316a-3498-a6d7-c1ca9d8ada59\",\"content\":{\"id\":\"aad02a95-316a-3498-a6d7-c1ca9d8ada59\",\"contentType\":\"STORY\",\"title\":\"South Africa Chemical and Industrial Gases Manufacuring Market Report 2025 | Sasol Leads the Charge in Green Chemical Solutions Amidst Industry Challenges\",\"description\":\"\",\"summary\":\"The South African basic chemicals and industrial gases industry is underpinned by large companies like Sasol, AECI, and Afrox, which are navigating challenges such as declining commodity prices, demand shifts, and decarbonization pressures. This report highlights Sasol's role in driving sustainable solutions through green hydrogen and biofuel initiatives. Market trends indicate growth in advanced materials and sustainable transport. However, supply chain vulnerabilities and fluctuating feedstock\",\"pubDate\":\"2025-09-23T13:47:00Z\",\"displayTime\":\"2025-09-23T13:47:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"originalWidth\":480,\"originalHeight\":58,\"caption\":\"\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/HP.E8HUfnyGeLtMAKwLgAQ--~B/aD01ODt3PTQ4MDthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":480,\"height\":58,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/ZNrcJSAuKNaLJIrDPv826A--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/9Pet2Q91O7OSjF5T5Rd0UA--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/globenewswire.com/93d5b27580f67db722dd7c112e43e8bc\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"GlobeNewswire\",\"url\":\"https://www.globenewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/south-africa-chemical-industrial-gases-134700768.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/south-africa-chemical-industrial-gases-134700768.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"3a116eb7-bc08-3719-94d9-fef09a2fa474\",\"content\":{\"id\":\"3a116eb7-bc08-3719-94d9-fef09a2fa474\",\"contentType\":\"STORY\",\"title\":\"PUBLICATION OF SASOL'S ANNUAL REPORTS FOR THE FINANCIAL YEAR ENDED 30 JUNE 2025\",\"description\":\"\",\"summary\":\"The following reports covering Sasol's financial year ended 30 June 2025 have been published on Sasol's website:\",\"pubDate\":\"2025-08-29T10:23:00Z\",\"displayTime\":\"2025-08-29T10:23:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/5002f0416982c7c6efe39ffa68d5469d\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/3CTYJjGB2nULEIXPHlCl0A--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/5002f0416982c7c6efe39ffa68d5469d\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/PQafyI34eHjTAovBTxZnWw--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/5002f0416982c7c6efe39ffa68d5469d\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/QiMTJTsRIeZy90UGfhpobw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/5002f0416982c7c6efe39ffa68d5469d\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/publication-sasols-annual-reports-financial-102300070.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/publication-sasols-annual-reports-financial-102300070.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"50dfd0a6-6db4-31d5-a8f4-4e91481bb2a8\",\"content\":{\"id\":\"50dfd0a6-6db4-31d5-a8f4-4e91481bb2a8\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: AUDITED FINANCIAL RESULTS FOR THE YEAR ENDED 30 JUNE 2025\",\"description\":\"\",\"summary\":\"Simon Baloyi, President and Chief Executive Officer, said: \\\"This year's results reflect the decisive actions we are taking to reshape Sasol for the future. We contained cash fixed cost increases below inflation, optimised capital spend, generated higher free cash flow and strengthened our balance sheet. We are advancing our strategic initiatives to restore the Southern Africa value chain, reset International Chemicals, and deliver our growth and transform ambitions. However, the global environme\",\"pubDate\":\"2025-08-25T10:15:00Z\",\"displayTime\":\"2025-08-25T10:15:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/7cbc1ca7fa45115277f80d726a0a4763\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/DOMEK9LFeWu3eqS9AZJxIQ--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/7cbc1ca7fa45115277f80d726a0a4763\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/pstR2z5N4uRm1w9TlWtm7A--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/7cbc1ca7fa45115277f80d726a0a4763\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/j0Ld2DeC5Gfl8P3wbLFNJg--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/7cbc1ca7fa45115277f80d726a0a4763\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-audited-financial-results-101500990.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-audited-financial-results-101500990.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"fcaa269f-a281-326c-9989-c7281a4b0776\",\"content\":{\"id\":\"fcaa269f-a281-326c-9989-c7281a4b0776\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: TRADING STATEMENT FOR THE YEAR ENDED 30 JUNE 2025\",\"description\":\"\",\"summary\":\"We refer to the SENS announcement of 22 July 2025, on the release of the quarterly production and sales metrics, where Sasol indicated that earnings per share (EPS) are expected to increase by more than 20%.\",\"pubDate\":\"2025-08-12T10:45:00Z\",\"displayTime\":\"2025-08-12T10:45:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/4281e24a7a72e2621a270926a4089929\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/bCtKFF1iyuBmYsJv_M8Zrw--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/4281e24a7a72e2621a270926a4089929\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/Vm8EnqETcn8Nn4o2m69v1A--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/4281e24a7a72e2621a270926a4089929\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/UsWCB7e6KdymjItRhqfH9A--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/4281e24a7a72e2621a270926a4089929\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-trading-statement-ended-104500683.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-trading-statement-ended-104500683.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"a7d8bc5a-ddb4-3e57-8d2a-7f89b543c948\",\"content\":{\"id\":\"a7d8bc5a-ddb4-3e57-8d2a-7f89b543c948\",\"contentType\":\"STORY\",\"title\":\"Sasol Commits to Next Generation Catalyst Supply for e-SAF Pioneer INERATEC\",\"description\":\"\",\"summary\":\"HAMBURG, Germany, July 23, 2025--Sasol Chemicals, a business of Sasol Ltd. (JSE: SOL: NYSE: SSL), and German startup INERATEC have signed a Letter of Intent (LoI) committing to the supply of Sasol’s next generation catalyst as soon as the development cycle is completed in 2026.\",\"pubDate\":\"2025-07-23T06:00:00Z\",\"displayTime\":\"2025-07-23T06:00:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/business-wire.com/a38c0b7889dd4c4cfefee650f35ad2e4\",\"originalWidth\":480,\"originalHeight\":320,\"caption\":\"Supplied with Sasol FT-catalyst: ERA ONE Frankfurt, INERATEC’s commercial scale e-Fuel plant. © INERATEC\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/ejzxAJVrgcyepz1iFuJsIw--~B/aD0zMjA7dz00ODA7YXBwaWQ9eXRhY2h5b24-/https://media.zenfs.com/en/business-wire.com/a38c0b7889dd4c4cfefee650f35ad2e4\",\"width\":480,\"height\":320,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/wC0f8ENhxWeH0FeEZRadvg--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/a38c0b7889dd4c4cfefee650f35ad2e4\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/vq92zKBvKLgj8lCSoqdIvA--~B/Zmk9c3RyaW07aD0yNTI7cT04MDt3PTMzNjthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/a38c0b7889dd4c4cfefee650f35ad2e4\",\"width\":336,\"height\":252,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"Business Wire\",\"url\":\"http://www.businesswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-commits-next-generation-catalyst-060000101.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-commits-next-generation-catalyst-060000101.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"6a910eb5-1a45-31df-878a-e3eee913e03b\",\"content\":{\"id\":\"6a910eb5-1a45-31df-878a-e3eee913e03b\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: PRODUCTION AND SALES METRICS AND TRADING STATEMENT FOR THE YEAR ENDED 30 JUNE 2025\",\"description\":\"\",\"summary\":\"Production and sales metrics for the year ended 30 June 2025\",\"pubDate\":\"2025-07-22T07:01:00Z\",\"displayTime\":\"2025-07-22T07:01:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/914aa74c81634de3b23795e79a11be33\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/RCezEHd9ZvmeU3S.qCc02A--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/914aa74c81634de3b23795e79a11be33\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/BmhYUrIfyb8pEkoNox6gIw--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/914aa74c81634de3b23795e79a11be33\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/X5.6StrX626FtTlixWOnBw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/914aa74c81634de3b23795e79a11be33\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-production-sales-metrics-070100525.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-production-sales-metrics-070100525.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"5c253878-0c61-3592-8a6f-66ed9664f718\",\"content\":{\"id\":\"5c253878-0c61-3592-8a6f-66ed9664f718\",\"contentType\":\"STORY\",\"title\":\"Sasol and Akuo Sign Virtual Power Purchase Agreement\",\"description\":\"\",\"summary\":\"HOUSTON, June 25, 2025--Sasol International Chemicals, a business of Sasol Ltd. (JSE: SOL, NYSE: SSL), and Akuo, a leading renewable energy producer and developer, announced the signing of a virtual power purchase agreement (VPPA), marking a significant milestone in Sasol's commitment to reducing its greenhouse gas emissions.\",\"pubDate\":\"2025-06-25T12:00:00Z\",\"displayTime\":\"2025-06-25T12:00:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/business-wire.com/8a16646ba641ab92d43701bb6a16001e\",\"originalWidth\":480,\"originalHeight\":466,\"caption\":\"\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/RYTcbc57O4.XLeBCiv.aLg--~B/aD00NjY7dz00ODA7YXBwaWQ9eXRhY2h5b24-/https://media.zenfs.com/en/business-wire.com/8a16646ba641ab92d43701bb6a16001e\",\"width\":480,\"height\":466,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/6DIgVSShqWz0tgtv.b5pPg--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/8a16646ba641ab92d43701bb6a16001e\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/8lecWBbTaujpdhm.aRfjbw--~B/Zmk9c3RyaW07aD0yNTI7cT04MDt3PTMzNjthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/business-wire.com/8a16646ba641ab92d43701bb6a16001e\",\"width\":336,\"height\":252,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"Business Wire\",\"url\":\"http://www.businesswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-akuo-sign-virtual-power-120000549.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-akuo-sign-virtual-power-120000549.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"073f7d47-b4fd-3502-bc6c-2c1a4994f6f8\",\"content\":{\"id\":\"073f7d47-b4fd-3502-bc6c-2c1a4994f6f8\",\"contentType\":\"STORY\",\"title\":\"SASOL AND TRANSNET SETTLE LEGAL DISPUTES\",\"description\":\"\",\"summary\":\"On 20 June 2024, Sasol announced that the High Court of South Africa handed down judgment on 18 June 2024 in favour of Sasol Oil (Pty) Ltd (Sasol Oil) and TotalEnergies Marketing South Africa (Pty) Ltd against Transnet SOC Limited (Transnet). In terms of that judgment, Transnet was ordered to make payment to Sasol Oil of the amount of R3.9 billion plus interest.\",\"pubDate\":\"2025-05-26T09:40:00Z\",\"displayTime\":\"2025-05-26T09:40:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/347aeb8e66870b22b8dc359bbd812f23\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/Cf3N3yUimUBlDRNhJMycsw--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/347aeb8e66870b22b8dc359bbd812f23\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/UH5IkIIL0ybvsDc36_Y3aQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/347aeb8e66870b22b8dc359bbd812f23\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/hKOX5c.AGMUJXqn_DY0pow--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/347aeb8e66870b22b8dc359bbd812f23\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-transnet-settle-legal-disputes-094000079.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-transnet-settle-legal-disputes-094000079.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"54abc7a8-b92b-39e9-afb0-46a31cd4a41f\",\"content\":{\"id\":\"54abc7a8-b92b-39e9-afb0-46a31cd4a41f\",\"contentType\":\"STORY\",\"title\":\"SASOL HOSTS CAPITAL MARKETS DAY AND THE SASOL LIMITED BOARD APPROVES A CHANGE IN DIVIDEND POLICY\",\"description\":\"\",\"summary\":\"Sasol Limited is hosting a Capital Markets Day today, 20 May 2025, to provide an update on its strategy aimed at strengthening the foundation business and positioning the Group for growth and transformation.\",\"pubDate\":\"2025-05-20T11:51:00Z\",\"displayTime\":\"2025-05-20T11:51:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/4db94de2f4395d373037f00c784e09c8\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/URz9Kv7xXnqmV8SV2eO_Ow--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/4db94de2f4395d373037f00c784e09c8\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/uMkoYws.wAP9pBwhyI93EA--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/4db94de2f4395d373037f00c784e09c8\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/I.sgIQay5YHzju8unln6kw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/4db94de2f4395d373037f00c784e09c8\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-hosts-capital-markets-day-115100025.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-hosts-capital-markets-day-115100025.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"0ee0b751-6664-39b8-962f-be077a1d97ec\",\"content\":{\"id\":\"0ee0b751-6664-39b8-962f-be077a1d97ec\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: PRODUCTION AND SALES METRICS FOR THE NINE MONTHS ENDED 31 MARCH 2025\",\"description\":\"\",\"summary\":\"Sasol has published its production and sales performance metrics for the nine months ended 31 March 2025 on the Company´s website at www.sasol.com, under the Investor Centre section: https://www.sasol.com/investor-centre/financial-results.\",\"pubDate\":\"2025-04-17T06:18:00Z\",\"displayTime\":\"2025-04-17T06:18:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/1052e6cc4867d724121f1d69ea0f41d8\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/XEjgYYFzDnbJPVPWLULt1w--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/1052e6cc4867d724121f1d69ea0f41d8\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/WdlV7L1Y44g4G0h9zTGYXg--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/1052e6cc4867d724121f1d69ea0f41d8\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/Bqlbw9DCk8MxKnOX6.qbqw--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/1052e6cc4867d724121f1d69ea0f41d8\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-production-sales-metrics-061800715.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-production-sales-metrics-061800715.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"64c529cf-f52d-3578-b659-d9381d3b7c97\",\"content\":{\"id\":\"64c529cf-f52d-3578-b659-d9381d3b7c97\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: REVIEWED FINANCIAL RESULTS FOR THE SIX MONTHS ENDED 31 DECEMBER 2024\",\"description\":\"\",\"summary\":\"Sasol's financial performance for the six months ended 31 December 2024 was impacted by a challenging macroeconomic and operating environment. Stringent cost and efficient capital management helped to off-set the impact and improve free cash flow generation compared to the six months ended 31 December 2023 (the prior period).\",\"pubDate\":\"2025-02-24T10:12:00Z\",\"displayTime\":\"2025-02-24T10:12:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/7234adb39acae3c7e4c50d5f4dfd775d\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/bgYFh6R.B0Vc1SC33v2Z2Q--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/7234adb39acae3c7e4c50d5f4dfd775d\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/hZMW56y26iQupHpOkZqc9g--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/7234adb39acae3c7e4c50d5f4dfd775d\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/rN_CiiPc_sMT5fdfT3Sfkg--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/7234adb39acae3c7e4c50d5f4dfd775d\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-reviewed-financial-results-101200180.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-reviewed-financial-results-101200180.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}},{\"id\":\"2a795446-3466-3735-9417-3be1c5ea3e07\",\"content\":{\"id\":\"2a795446-3466-3735-9417-3be1c5ea3e07\",\"contentType\":\"STORY\",\"title\":\"SASOL LIMITED: TRADING STATEMENT FOR THE SIX MONTHS ENDED 31 DECEMBER 2024\",\"description\":\"\",\"summary\":\"In terms of paragraph 3.4(b)(i) of the Listing Requirements of the JSE Limited (JSE), a company listed on the JSE is required to publish a Trading statement as soon as it is satisfied that a reasonable degree of certainty exists that the financial results for the next period to be reported on, will differ by at least 20% from the financial result for the previous corresponding period.\",\"pubDate\":\"2025-02-05T08:01:00Z\",\"displayTime\":\"2025-02-05T08:01:00Z\",\"isHosted\":true,\"bypassModal\":false,\"previewUrl\":null,\"thumbnail\":{\"originalUrl\":\"https://media.zenfs.com/en/prnewswire.com/5d2db831d6ea63e5e4a334f7744b7a2c\",\"originalWidth\":16,\"originalHeight\":16,\"caption\":\"Cision\",\"resolutions\":[{\"url\":\"https://s.yimg.com/uu/api/res/1.2/MpxcdRMSzZLYJSZ4MhEfOg--~B/aD0xNjt3PTE2O2FwcGlkPXl0YWNoeW9u/https://media.zenfs.com/en/prnewswire.com/5d2db831d6ea63e5e4a334f7744b7a2c\",\"width\":16,\"height\":16,\"tag\":\"original\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/XL4YU6fzCH9c.1qdxUckfQ--~B/Zmk9c3RyaW07aD0xMjY7cT04MDt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/5d2db831d6ea63e5e4a334f7744b7a2c\",\"width\":168,\"height\":126,\"tag\":\"168x126|1|80\"},{\"url\":\"https://s.yimg.com/uu/api/res/1.2/UCQTocumcSYH2eM_iHPmRA--~B/Zmk9c3RyaW07aD0xMjY7cT05NTt3PTE2ODthcHBpZD15dGFjaHlvbg--/https://media.zenfs.com/en/prnewswire.com/5d2db831d6ea63e5e4a334f7744b7a2c\",\"width\":168,\"height\":126,\"tag\":\"168x126|2|80\"}]},\"provider\":{\"displayName\":\"PR Newswire\",\"url\":\"https://www.prnewswire.com/\"},\"canonicalUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-trading-statement-six-080100847.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"clickThroughUrl\":{\"url\":\"https://finance.yahoo.com/news/sasol-limited-trading-statement-six-080100847.html\",\"site\":\"finance\",\"region\":\"US\",\"lang\":\"en-US\"},\"metadata\":null,\"finance\":{\"premiumFinance\":{\"isPremiumNews\":false,\"isPremiumFreeNews\":false}},\"storyline\":null}}]}},\"status\":\"OK\"}"
                }</script>
            '''
            target_script = soup.find(find_ncp_script)  # todo:这种用法很高级啊
            if target_script:
                json_text = target_script.text.strip()
                json_data = json.loads(json_text)
                # logger.success(json_data)
                body = json_data.get("body")
                if body:
                    json_body = json.loads(body)
                    # todo:payload里面的，可删除掉
                    remainingCount = json_body.get("payload", {}).get("gqlVariables", {}).get("tickerStream", {}).get(
                        "pagination", {}).get("remainingCount")
                    if remainingCount is None:
                        remainingCount = json_body.get("data", {}).get("tickerStream", {}).get("pagination", {}).get(
                            "remainingCount")
                        return remainingCount
            return 1

        source_excel_file = os.path.join(self.data_root, "quote_total.xlsx")
        df = pd.read_excel(source_excel_file)
        current_task_fold = os.path.join(self.data_root, "news_list", "html")
        if not os.path.exists(current_task_fold):
            os.makedirs(current_task_fold)
        df = df[df['need_to_crawl'] == 1]
        total_data_list = list()
        for index, row in df.iterrows():
            row_dict = row.to_dict()
            symbol = row_dict['symbol']
            # todo:html下拉，监听接口
            # todo:https://finance.yahoo.com/quote/LLY/latest-news/
            # todo:https://finance.yahoo.com/quote/LLY/earnings-calls/
            # todo:https://finance.yahoo.com/quote/LLY/press-releases/
            # todo:https://finance.yahoo.com/quote/LLY/sec-filing/
            for page_mode in ['latest-news', 'earnings-calls', 'press-releases', 'sec-filing']:
                if page_mode in ['earnings-calls', 'sec-filing', 'latest-news', 'press-releases']:  # todo:只有一页html
                    current_task_fold = os.path.join(self.data_root, "news_list", page_mode, "html")
                    if not os.path.exists(current_task_fold):
                        os.makedirs(current_task_fold)
                    page_url = f"https://finance.yahoo.com/quote/{symbol}/{page_mode}/"
                    unique_id = f"{symbol.lower()}_{page_mode.lower()}"
                    html_file_path = os.path.join(current_task_fold, f"{unique_id}.html")
                    if not os.path.exists(html_file_path):
                        for i in range(3):
                            if self.fetch_flag:
                                html_content = self.fetch_html_data(html_url=page_url)
                            else:
                                html_content = self.get_base_page(url=page_url)
                            if check_page_valid(html_content):
                                self.block_times = 0
                                with open(html_file_path, "w", encoding='utf-8') as f:
                                    f.write(html_content)
                                break
                            else:
                                logger.debug("try again")
                                logger.error(html_content)
                                logger.error(len(html_content))
                                self.block_times += 1
                        if self.block_times >= 3:
                            if not self.fetch_flag:
                                self.update_cookie_local()
                            html_content = ""
                            # self.handle_task_three()
                        if self.block_times >= 10:
                            logger.error("help me")
                            input()
                    else:
                        with open(html_file_path, "r", encoding='utf-8') as f:
                            html_content = f.read()
                    data_list = parse_news_list(html_content, page_mode)
                    # logger.info(page_mode)
                    # logger.info(page_url)
                    # logger.info(data_list)
                    for data_dict in data_list:
                        # todo:删除一些字段
                        data_dict.update(row_dict)
                        total_data_list.append(data_dict)

                # todo:特殊处理
                if page_mode in ['latest-news', 'press-releases']:  # todo:加载html页面，监听xhr，保存到本地文件
                    max_scrolling_time = 10
                    current_task_fold = os.path.join(self.data_root, "news_list", page_mode, "html")
                    # todo:读取对应的html页面，判断是否有20条数据
                    unique_id = f"{symbol.lower()}_{page_mode.lower()}"
                    html_file_path = os.path.join(current_task_fold, f"{unique_id}.html")
                    if os.path.exists(html_file_path):
                        with open(html_file_path, "r", encoding='utf-8') as f:
                            html_content = f.read()
                        # todo:只是判断长度
                        data_list = parse_news_list(html_content, page_mode)
                        l = len(data_list)
                        remainingCount = extract_remainingCount(html_content)  # todo:默认返回1
                        logger.warning(f"l:{l}")
                        logger.warning(f"remainingCount:{remainingCount}")
                        # todo:当数量不少于20的时候，remainingCount参与运算，确定有剩余(>0)的时候，继续采集
                        # todo:extract_remainingCount默认返回1，也就是说当remainingCount这个字段不存在的时候，只参考len(data_list) >=20这一部分
                        if len(data_list) >= 20 and remainingCount > 0:
                            page_url = f"https://finance.yahoo.com/quote/{symbol}/{page_mode}/"
                            self.page.run_cdp("Network.enable")
                            # todo:https://finance.yahoo.com/xhr/ncp?location=US&queryRef=latestNews&serviceKey=ncp_fin&listName=AMGN-latest-news&lang=en-US&region=US
                            # todo:https://finance.yahoo.com/xhr/ncp?location=US&queryRef=pressRelease&serviceKey=ncp_fin&listName=WPS.MU-press-releases&lang=en-US&region=US
                            patterns = [
                                {
                                    "urlPattern": "https://finance.yahoo.com/xhr/ncp?location=US&queryRef=latestNews&serviceKey=ncp_fin*",
                                    "resourceType": "XHR",
                                    "requestStage": "Request"  # todo:在请求阶段开始拦截，但可以继续扩展到响应阶段
                                },
                                {
                                    "urlPattern": "https://finance.yahoo.com/xhr/ncp?location=US&queryRef=pressRelease&serviceKey=ncp_fin*",
                                    "resourceType": "XHR",
                                    "requestStage": "Request"  # todo:在请求阶段开始拦截，但可以继续扩展到响应阶段
                                },
                            ]
                            self.page.run_cdp("Fetch.enable", patterns=patterns)
                            # todo:target_responses = {}
                            target_requestIds = list()

                            def handle_requestPaused(**kwargs):
                                requestId = kwargs["requestId"]
                                # todo:logger.error(requestId)#todo:interception-job-6032.0
                                request = kwargs["request"]
                                url = request["url"]
                                # todo:postDataEntries=request["postDataEntries"]
                                postData = request["postData"]
                                if not 'responseStatusCode' in kwargs:
                                    logger.warning(f"拦截到请求体,url:{url}")
                                    postData_dict = json.loads(postData)
                                    remainingCount = postData_dict.get("payload", {}).get("gqlVariables", {}).get(
                                        "tickerStream", {}).get("pagination", {}).get("remainingCount")
                                    postData_dict['serviceConfig']['snippetCount'] = remainingCount
                                    '''
                                    {'payload': {'gqlVariables': {'tickerStream': {'pagination': {'requestedCount': 20, 'contentOverrides': {'681dfc3b-699f-3959-b73f-7c353e9b1357': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c1909076-62b6-3d39-a168-b967aef55ebb': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b9a1d61b-a839-322d-bc84-5691f9de1ba1': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c93ed7ab-3ba0-358c-8c7b-96c3bf29a694': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b4d61149-297c-3fad-b097-91b959a61dc3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '7bb069e7-bc50-3a72-b873-42b08cbc40f1': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4ae810b9-a468-3544-8ece-a3aa3f84e898': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3854c951-b5e4-360e-8872-cccf6e10719d': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ddc409d8-b403-32ca-b11a-d4dea13ac06d': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '214604ac-59bd-3979-8645-c4dcca22c64c': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ea76f353-b52d-3803-8067-0fc3362a56ab': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '56a1638d-208a-362c-b6c1-4466c0dc238f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'eae4f9e2-d7ac-3474-9f59-cd56b81ffb43': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6805a0df-8de7-35d0-9a77-7dc78f9ec2cb': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '61053a3e-d60c-370b-98ff-ece4e65a8428': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'df99583a-961c-3066-af61-8929c2274e54': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'eaa6a3fb-c3ed-3de9-87f0-944c46944b19': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '47e0ed58-37b4-3e1c-9297-6f9fa81ac65b': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '819d97c4-3f5e-34e4-ac5d-e24177130eab': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '93df7988-62ba-358c-b066-2b0c67b82207': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '374c2964-0680-370e-aca5-3793ac0bf558': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '425e29d8-fd40-3c39-816e-8140f8a35191': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '73e0e23d-0fe5-3bff-9e9a-e77f32222c2f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '2557bbd5-9238-392f-b52a-c4c85ce12ee2': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b74fd794-633c-3798-8ebe-d0bcd4f30f16': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e034cb90-472b-3684-b0bc-11a16a5bc07c': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b4ef9e29-a8ae-3ee1-b45b-b174bc50f643': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'fadfedb5-e66b-3e6b-9408-1cbdbbd39ac6': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f825b42a-e49e-395b-8daa-1e884bc08389': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd252c1c9-260a-3e31-a52d-81651be33fa3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e386b5c1-6879-3c66-b9c6-cc594585ee6d': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ad30bb22-e790-3688-873b-8a70132e2ef4': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4b81acd1-f578-31da-9c42-1470e07f7d36': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '98e0fce4-30ed-3d4a-b715-20c5416f74de': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'bbad2dee-7b5d-3d92-9d82-6c610385b4c5': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '378c9a7c-59e4-3161-9e67-936c0c11d9b5': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0d952952-ad26-3fd0-baa1-e0faee5abab4': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6b9e99c6-f158-3ba0-9e8e-c073441e37de': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0783c50e-223c-3d96-9b95-66573b9729cd': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '07309e0a-c598-3206-9528-729e7740dd46': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '02cbdbf8-97ca-313b-b046-3cce271794dc': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6aa5b729-0530-36c7-83ac-16dd0a9b8017': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'af8a6b09-b4e2-3e8b-9bfe-23b91791e4fe': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '1a4a2ef0-0bdd-3fa9-aa12-9012d4e83210': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5bc5ae2b-401e-3200-b9b6-113f0cdafe8a': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '145c70fb-5c36-33b2-a715-af8eb371d0e7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b8a16aca-500d-377c-b63c-956852e0d791': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '740b2185-7342-3613-b885-42409706eea9': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '06f30ef1-249a-37a6-84e8-655850fc9a45': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a8ba17b4-070c-3d5c-9a7b-3b32e5fab543': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4562a038-ccea-34de-bd89-d164f9e92813': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3d533200-97e2-3ef1-9f27-1e83187eac8e': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '2447bdef-c1b8-3089-b20d-fad229f5398f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6f4cbef3-16db-35e5-9aee-9e59d8b1d7b2': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '35831723-55b0-325f-a821-27ad848515ea': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e8042034-e8b1-3774-93e0-2ebead63bcb4': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '915db561-633b-3f6d-b351-e6a3482bbecb': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f20ea56f-760f-3d57-8883-56c96693da57': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '7d330b72-8b97-3c27-9a4b-e5cfacf73b93': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '98e4475c-5685-373b-ab80-d8d6f466f21d': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '26882e61-30d1-3add-9055-51b8198d1a7f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '729780e4-c408-3211-91f1-a972edd13f95': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '96b245a4-6695-3328-ab30-aa10a3767980': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '48f574d9-4b79-3769-a270-c05e5622a859': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '76ea1524-77ba-3c6e-9764-ef47334c8114': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '7f3d2313-7c01-3ae9-9bce-518bad72e297': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd7401f01-9dc3-3660-9c6b-c8b5e7105bb5': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '69ff09d2-accc-385b-815c-e15655ec09f6': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '59136c7d-c07c-3337-bb04-f557ffab7359': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5ec32a4e-590f-3fcd-8b51-7ec88f447c7f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ac3f0c1d-42ae-3a05-a21f-ec8f1050cabd': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f80b0bdc-8ad6-38a0-9b41-682c715706a2': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '37c56788-d9ce-35fe-bfb5-a4423c150285': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0f363598-5563-3db6-90ee-87e710c19563': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e2ebfef6-5169-3294-ab6c-d2e070173543': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5bdcb565-d6b9-3609-b379-2042080c9fec': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '59feac4e-8e60-3f53-862c-363cfd1787d7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3a6095ba-9f66-3271-8314-a95361555f47': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '33073705-b7af-32b0-b8c2-47d8273ed7f3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '02e3593d-6593-386e-a424-a6c4994f7d94': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a30bc49e-b601-3bd7-aa3d-a83a69c76339': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4384ec04-1244-3cd1-9c3c-3b8bbcaa1fd2': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd45963a7-39d8-3aca-8dca-79e49144c786': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '18cdfd27-91e2-338a-bb36-3c63f7e28f9d': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '2204e15e-4933-348d-b3ef-67cd69aa2440': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd5a28b18-471a-3ab6-90da-1e3fb1b0dc57': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd664b72c-72b8-3bd5-950d-3bf082db0a6a': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5cb2588c-3a0d-3d8d-9e2b-3037f5604f03': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd042941c-d91a-383e-bbf2-4e5985fcb1c9': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4ade4289-f9e1-37be-bb37-255eee8ec5e9': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '012933b6-52ff-35e9-80ca-99635c8b3709': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6d4a6b33-f699-33c1-84ce-c040158553c9': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '672353b0-5657-39a6-8721-33a4c5ad51b1': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c966b014-70d7-3618-a815-738838909b9f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'df8571b5-68cc-327e-a108-875693a1ae07': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f4799a89-17d5-333f-9164-4867db02b4ad': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0e614fbd-ab64-3d44-b55f-87ff537c1933': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '8953f111-c1df-3ebe-8724-eb502c357cb2': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '369d2785-54a1-35d6-ab76-12b8856383d6': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '73ae8415-9975-31cc-94a6-a00e26ba0cc3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c7bf9d9e-617d-3576-8690-6a90b4395a03': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6f6a9f48-994d-37d6-b7a9-88000224bfe4': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3150a5d5-67a0-329f-904d-ce6c698bcc84': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b2d65d65-e065-3a09-a258-230b0f95f9d7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b729d796-6090-3277-8d60-8c9e2c76d2f8': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'dbc759c4-aae7-3e22-bbe4-50059d46607f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0cfe7c09-9bfb-37f0-ae5f-ab6ea031d57f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'eade46fb-e89a-39a0-ba25-5914e5a370f7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '9adffb4b-b400-3950-998c-74a428b10017': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5a8829c4-81db-3929-abc8-6f0a5eb47405': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '140de49b-4b98-3366-a56e-15e81cef87ba': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'dd7c84b5-ccb9-3c10-a55e-d62586e1a691': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd327a9bc-5ca3-3cef-8f95-e5545c7f4a3a': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '6dcb22cd-b4c9-3709-b8ba-0b35522c1e26': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd86586b9-e4b4-32ff-983c-11a28b54fb2f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ef97dee0-0500-39dd-86ae-2a77edd78a85': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a0388ab4-1543-3d9c-973e-fd548e0f9ee7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c43e6045-8d88-3173-8f07-6c915640c70b': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '36b91505-ff7d-3018-bbf9-90cd546721ef': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0f365533-290b-3afd-b1e1-9ad36ee8d8b0': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '256075b5-3535-3acf-bf2a-b0da25e3a4b8': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '9f4061b9-a9c9-322f-8657-b758d8618b3f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'fa39b66f-94aa-330b-8544-d5ec2ccdc71a': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c7c9a757-827c-3b68-b2fe-069a580ce2aa': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '131d9aa7-0f0a-3764-a67d-9b26a5eb0b27': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '474b23a3-a8af-31f6-b3b7-08db9ceaf561': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b1cb2138-6ab4-34e9-9c0d-5f0fd6877529': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f42fa37f-0d98-327b-9457-50fafe2dd3f3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b317c3e7-867d-34d8-b9de-6af878995067': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a0601693-d9d8-3c30-8626-b14a69d8904b': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b7f108a7-6bcb-31d0-8ee6-8b5f536bb1ab': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5d6977b5-0ac4-3855-97c5-b0cb614440bc': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3bb9ce0d-cd24-370e-b353-cabcf9c3e148': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '93146cd7-3e00-398e-87ec-7e44ac682e22': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5857c405-5cdd-3176-abf9-92c91ca2c91f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e81d3575-e7b6-3c20-807f-ab622168480f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0d0f54e8-f4af-335b-ba84-8a12a2413a05': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a5f1f8f1-2cc6-3bcb-8a71-3fb005851b60': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '01025fea-52b7-3054-99e8-e651ec65f156': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b937f297-83fb-3b52-9bff-14de89516881': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'b869c86c-7457-345a-ab59-1965107e00c1': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5d85c20b-6f88-3642-b17d-2a75992454a0': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd5f6e2e3-552e-3637-b799-6ec375564f16': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0e7d813b-56fb-3efd-a750-60fccc35af95': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '7a1a3caa-1e88-3458-a2e5-71ced2ff2aef': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3a58eef6-6961-33b8-9484-58471c49b6d5': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '2e5c298e-9053-30a3-a4e4-790dda401348': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '754a9d7f-a99c-3579-b60c-c2accfb60326': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'aa393e69-1509-3154-bd82-ddb1f8ea2e9b': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'dbef0a86-da05-3aa0-aa6c-bb185797a66b': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'fa63d35f-4e6a-3ffc-9338-2ed7c3c4505e': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'da97f998-14aa-38ca-ae6f-59d33995fcea': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'f9735efe-841b-3747-9c18-21463a792aed': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c3ae4cb9-02a8-34a9-b3ba-d3c38089cba7': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '62331cba-2a7a-3ab6-824c-e3a1e260db81': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a88f3902-40ad-32ec-a069-9e3658ae2f23': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '16938e08-6b7c-39b4-8738-50181d861762': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '729e5b89-1a87-3a8e-80ef-445a412d9486': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3f64c471-cbfa-35a2-a1a0-6563607c08fb': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'caa10070-74b8-351c-bb79-6ec5916a4f2f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '0cdd05f8-95ac-3c7b-af81-9f18ce86fe09': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'ae4e3d36-cce8-3b10-a169-5a64e6bb0ffd': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '4d2b33bb-0857-3530-b32c-369558f085fa': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a93024f2-b9a5-3d87-a8e4-7ea6ccd97ea8': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'c1c49e95-8e70-327e-b33e-ea0209c16e85': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '78664ae1-f536-3a13-9857-ea5c2d875d42': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '79b6f4e8-8169-310b-a530-7c29d15e3f04': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '1c9afdc4-2ac2-3e6e-86d1-9051be7ce074': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '2e4cff31-c34b-35db-b08f-e90c0feb6b95': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '74f61088-5475-3fbb-afa7-0ed56151ae9c': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '5e127aa2-1435-3925-a4f7-8a7d5b318585': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'dce4c538-7148-3196-b245-329ed22e7360': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'a7b57585-800f-30d6-a39c-abba4f0a1456': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '3c85cd72-035f-3e33-a096-418f2ffc02e1': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '37c7936c-10fc-350a-b08f-22567d232b1e': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '14706e98-061c-31dc-8489-2220466d5dc3': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'e5571edf-49f1-3cd9-99e8-fc51db1fe4ab': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'cc6b209f-e4bb-3174-b0c9-9edfac1c9d27': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, '42491ba8-06b6-3ee4-b3a9-8d81b25ddef8': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}, 'd74e8b75-9a09-3e6b-b5ee-a87839a3723f': {'list': '9815e400-c5fd-11e9-9fff-40d60c11b0a1', 'editorsPick': False}}, 'remainingCount': 180, 'uuids': '5cb2588c-3a0d-3d8d-9e2b-3037f5604f03:STORY,9f4061b9-a9c9-322f-8657-b758d8618b3f:STORY,3d533200-97e2-3ef1-9f27-1e83187eac8e:STORY,b8a16aca-500d-377c-b63c-956852e0d791:STORY,b7f108a7-6bcb-31d0-8ee6-8b5f536bb1ab:STORY,ef97dee0-0500-39dd-86ae-2a77edd78a85:STORY,681dfc3b-699f-3959-b73f-7c353e9b1357:STORY,c7c9a757-827c-3b68-b2fe-069a580ce2aa:STORY,d042941c-d91a-383e-bbf2-4e5985fcb1c9:STORY,d664b72c-72b8-3bd5-950d-3bf082db0a6a:STORY,7f3d2313-7c01-3ae9-9bce-518bad72e297:STORY,eade46fb-e89a-39a0-ba25-5914e5a370f7:STORY,9adffb4b-b400-3950-998c-74a428b10017:STORY,5857c405-5cdd-3176-abf9-92c91ca2c91f:STORY,69ff09d2-accc-385b-815c-e15655ec09f6:STORY,b9a1d61b-a839-322d-bc84-5691f9de1ba1:STORY,0f365533-290b-3afd-b1e1-9ad36ee8d8b0:STORY,a0388ab4-1543-3d9c-973e-fd548e0f9ee7:STORY,caa10070-74b8-351c-bb79-6ec5916a4f2f:STORY,ea76f353-b52d-3803-8067-0fc3362a56ab:STORY,d5f6e2e3-552e-3637-b799-6ec375564f16:STORY,131d9aa7-0f0a-3764-a67d-9b26a5eb0b27:STORY,a0601693-d9d8-3c30-8626-b14a69d8904b:STORY,ad30bb22-e790-3688-873b-8a70132e2ef4:STORY,6d4a6b33-f699-33c1-84ce-c040158553c9:STORY,3150a5d5-67a0-329f-904d-ce6c698bcc84:STORY,6f4cbef3-16db-35e5-9aee-9e59d8b1d7b2:STORY,729e5b89-1a87-3a8e-80ef-445a412d9486:STORY,bbad2dee-7b5d-3d92-9d82-6c610385b4c5:STORY,ddc409d8-b403-32ca-b11a-d4dea13ac06d:STORY,b4d61149-297c-3fad-b097-91b959a61dc3:STORY,474b23a3-a8af-31f6-b3b7-08db9ceaf561:STORY,7bb069e7-bc50-3a72-b873-42b08cbc40f1:STORY,d45963a7-39d8-3aca-8dca-79e49144c786:STORY,c3ae4cb9-02a8-34a9-b3ba-d3c38089cba7:STORY,33073705-b7af-32b0-b8c2-47d8273ed7f3:STORY,b1cb2138-6ab4-34e9-9c0d-5f0fd6877529:STORY,5e127aa2-1435-3925-a4f7-8a7d5b318585:STORY,c966b014-70d7-3618-a815-738838909b9f:STORY,2447bdef-c1b8-3089-b20d-fad229f5398f:STORY,f825b42a-e49e-395b-8daa-1e884bc08389:STORY,b729d796-6090-3277-8d60-8c9e2c76d2f8:STORY,0783c50e-223c-3d96-9b95-66573b9729cd:STORY,ac3f0c1d-42ae-3a05-a21f-ec8f1050cabd:STORY,76ea1524-77ba-3c6e-9764-ef47334c8114:STORY,35831723-55b0-325f-a821-27ad848515ea:STORY,3bb9ce0d-cd24-370e-b353-cabcf9c3e148:STORY,012933b6-52ff-35e9-80ca-99635c8b3709:STORY,dbc759c4-aae7-3e22-bbe4-50059d46607f:STORY,d252c1c9-260a-3e31-a52d-81651be33fa3:STORY,6aa5b729-0530-36c7-83ac-16dd0a9b8017:STORY,d327a9bc-5ca3-3cef-8f95-e5545c7f4a3a:STORY,ae4e3d36-cce8-3b10-a169-5a64e6bb0ffd:STORY,18cdfd27-91e2-338a-bb36-3c63f7e28f9d:STORY,14706e98-061c-31dc-8489-2220466d5dc3:STORY,3a58eef6-6961-33b8-9484-58471c49b6d5:STORY,62331cba-2a7a-3ab6-824c-e3a1e260db81:STORY,0f363598-5563-3db6-90ee-87e710c19563:STORY,f42fa37f-0d98-327b-9457-50fafe2dd3f3:STORY,01025fea-52b7-3054-99e8-e651ec65f156:STORY,378c9a7c-59e4-3161-9e67-936c0c11d9b5:STORY,e5571edf-49f1-3cd9-99e8-fc51db1fe4ab:STORY,c1909076-62b6-3d39-a168-b967aef55ebb:STORY,eae4f9e2-d7ac-3474-9f59-cd56b81ffb43:STORY,e81d3575-e7b6-3c20-807f-ab622168480f:STORY,c43e6045-8d88-3173-8f07-6c915640c70b:STORY,93146cd7-3e00-398e-87ec-7e44ac682e22:STORY,d5a28b18-471a-3ab6-90da-1e3fb1b0dc57:STORY,754a9d7f-a99c-3579-b60c-c2accfb60326:STORY,3c85cd72-035f-3e33-a096-418f2ffc02e1:STORY,42491ba8-06b6-3ee4-b3a9-8d81b25ddef8:STORY,425e29d8-fd40-3c39-816e-8140f8a35191:STORY,79b6f4e8-8169-310b-a530-7c29d15e3f04:STORY,c1c49e95-8e70-327e-b33e-ea0209c16e85:STORY,4b81acd1-f578-31da-9c42-1470e07f7d36:STORY,0d952952-ad26-3fd0-baa1-e0faee5abab4:STORY,2204e15e-4933-348d-b3ef-67cd69aa2440:STORY,256075b5-3535-3acf-bf2a-b0da25e3a4b8:STORY,61053a3e-d60c-370b-98ff-ece4e65a8428:STORY,dbef0a86-da05-3aa0-aa6c-bb185797a66b:STORY,819d97c4-3f5e-34e4-ac5d-e24177130eab:STORY,6b9e99c6-f158-3ba0-9e8e-c073441e37de:STORY,a7b57585-800f-30d6-a39c-abba4f0a1456:STORY,da97f998-14aa-38ca-ae6f-59d33995fcea:STORY,8953f111-c1df-3ebe-8724-eb502c357cb2:STORY,96b245a4-6695-3328-ab30-aa10a3767980:STORY,e2ebfef6-5169-3294-ab6c-d2e070173543:STORY,729780e4-c408-3211-91f1-a972edd13f95:STORY,6805a0df-8de7-35d0-9a77-7dc78f9ec2cb:STORY,dd7c84b5-ccb9-3c10-a55e-d62586e1a691:STORY,2e5c298e-9053-30a3-a4e4-790dda401348:STORY,3a6095ba-9f66-3271-8314-a95361555f47:STORY,59136c7d-c07c-3337-bb04-f557ffab7359:STORY,b4ef9e29-a8ae-3ee1-b45b-b174bc50f643:STORY,a88f3902-40ad-32ec-a069-9e3658ae2f23:STORY,0e7d813b-56fb-3efd-a750-60fccc35af95:STORY,56a1638d-208a-362c-b6c1-4466c0dc238f:STORY,df99583a-961c-3066-af61-8929c2274e54:STORY,f4799a89-17d5-333f-9164-4867db02b4ad:STORY,f80b0bdc-8ad6-38a0-9b41-682c715706a2:STORY,16938e08-6b7c-39b4-8738-50181d861762:STORY,1c9afdc4-2ac2-3e6e-86d1-9051be7ce074:STORY,7a1a3caa-1e88-3458-a2e5-71ced2ff2aef:STORY,5bc5ae2b-401e-3200-b9b6-113f0cdafe8a:STORY,dce4c538-7148-3196-b245-329ed22e7360:STORY,07309e0a-c598-3206-9528-729e7740dd46:STORY,df8571b5-68cc-327e-a108-875693a1ae07:STORY,5d6977b5-0ac4-3855-97c5-b0cb614440bc:STORY,5a8829c4-81db-3929-abc8-6f0a5eb47405:STORY,fa63d35f-4e6a-3ffc-9338-2ed7c3c4505e:STORY,0d0f54e8-f4af-335b-ba84-8a12a2413a05:STORY,a8ba17b4-070c-3d5c-9a7b-3b32e5fab543:STORY,b869c86c-7457-345a-ab59-1965107e00c1:STORY,6dcb22cd-b4c9-3709-b8ba-0b35522c1e26:STORY,eaa6a3fb-c3ed-3de9-87f0-944c46944b19:STORY,cc6b209f-e4bb-3174-b0c9-9edfac1c9d27:STORY,36b91505-ff7d-3018-bbf9-90cd546721ef:STORY,915db561-633b-3f6d-b351-e6a3482bbecb:STORY,c7bf9d9e-617d-3576-8690-6a90b4395a03:STORY,374c2964-0680-370e-aca5-3793ac0bf558:STORY,06f30ef1-249a-37a6-84e8-655850fc9a45:STORY,b937f297-83fb-3b52-9bff-14de89516881:STORY,214604ac-59bd-3979-8645-c4dcca22c64c:STORY,4ae810b9-a468-3544-8ece-a3aa3f84e898:STORY,5bdcb565-d6b9-3609-b379-2042080c9fec:STORY,98e0fce4-30ed-3d4a-b715-20c5416f74de:STORY,02cbdbf8-97ca-313b-b046-3cce271794dc:STORY,0cfe7c09-9bfb-37f0-ae5f-ab6ea031d57f:STORY,5ec32a4e-590f-3fcd-8b51-7ec88f447c7f:STORY,145c70fb-5c36-33b2-a715-af8eb371d0e7:STORY,74f61088-5475-3fbb-afa7-0ed56151ae9c:STORY,78664ae1-f536-3a13-9857-ea5c2d875d42:STORY,f20ea56f-760f-3d57-8883-56c96693da57:STORY,e8042034-e8b1-3774-93e0-2ebead63bcb4:STORY,7d330b72-8b97-3c27-9a4b-e5cfacf73b93:STORY,3854c951-b5e4-360e-8872-cccf6e10719d:STORY,d7401f01-9dc3-3660-9c6b-c8b5e7105bb5:STORY,af8a6b09-b4e2-3e8b-9bfe-23b91791e4fe:STORY,740b2185-7342-3613-b885-42409706eea9:STORY,0cdd05f8-95ac-3c7b-af81-9f18ce86fe09:STORY,4562a038-ccea-34de-bd89-d164f9e92813:STORY,aa393e69-1509-3154-bd82-ddb1f8ea2e9b:STORY,59feac4e-8e60-3f53-862c-363cfd1787d7:STORY,c93ed7ab-3ba0-358c-8c7b-96c3bf29a694:STORY,4384ec04-1244-3cd1-9c3c-3b8bbcaa1fd2:STORY,369d2785-54a1-35d6-ab76-12b8856383d6:STORY,b2d65d65-e065-3a09-a258-230b0f95f9d7:STORY,4d2b33bb-0857-3530-b32c-369558f085fa:STORY,2557bbd5-9238-392f-b52a-c4c85ce12ee2:STORY,02e3593d-6593-386e-a424-a6c4994f7d94:STORY,fadfedb5-e66b-3e6b-9408-1cbdbbd39ac6:STORY,26882e61-30d1-3add-9055-51b8198d1a7f:STORY,47e0ed58-37b4-3e1c-9297-6f9fa81ac65b:STORY,b74fd794-633c-3798-8ebe-d0bcd4f30f16:STORY,37c56788-d9ce-35fe-bfb5-a4423c150285:STORY,672353b0-5657-39a6-8721-33a4c5ad51b1:STORY,98e4475c-5685-373b-ab80-d8d6f466f21d:STORY,d86586b9-e4b4-32ff-983c-11a28b54fb2f:STORY,4ade4289-f9e1-37be-bb37-255eee8ec5e9:STORY,a30bc49e-b601-3bd7-aa3d-a83a69c76339:STORY,e386b5c1-6879-3c66-b9c6-cc594585ee6d:STORY,93df7988-62ba-358c-b066-2b0c67b82207:STORY,e034cb90-472b-3684-b0bc-11a16a5bc07c:STORY,f9735efe-841b-3747-9c18-21463a792aed:STORY,3f64c471-cbfa-35a2-a1a0-6563607c08fb:STORY,73ae8415-9975-31cc-94a6-a00e26ba0cc3:STORY,5d85c20b-6f88-3642-b17d-2a75992454a0:STORY,b317c3e7-867d-34d8-b9de-6af878995067:STORY,0e614fbd-ab64-3d44-b55f-87ff537c1933:STORY,d74e8b75-9a09-3e6b-b5ee-a87839a3723f:STORY,73e0e23d-0fe5-3bff-9e9a-e77f32222c2f:STORY,1a4a2ef0-0bdd-3fa9-aa12-9012d4e83210:STORY,2e4cff31-c34b-35db-b08f-e90c0feb6b95:STORY,a5f1f8f1-2cc6-3bcb-8a71-3fb005851b60:STORY,a93024f2-b9a5-3d87-a8e4-7ea6ccd97ea8:STORY,fa39b66f-94aa-330b-8544-d5ec2ccdc71a:STORY,6f6a9f48-994d-37d6-b7a9-88000224bfe4:STORY,140de49b-4b98-3366-a56e-15e81cef87ba:STORY,48f574d9-4b79-3769-a270-c05e5622a859:STORY,37c7936c-10fc-350a-b08f-22567d232b1e:STORY'}}}}, 'serviceConfig': {'count': 250, 'imageTags': ['168x126|1|80', '168x126|2|80'], 'thumbnailSizes': ['170x128'], 'spaceId': '95993639', 'snippetCount': 180, 's': ['WPS.MU']}, 'session': {'consent': {'allowContentPersonalization': True, 'allowCrossDeviceMapping': True, 'allowFirstPartyAds': True, 'allowSellPersonalInfo': True, 'canEmbedThirdPartyContent': True, 'canSell': True, 'consentedVendors': [], 'allowAds': True, 'allowOnlyLimitedAds': False, 'rejectedAllConsent': False, 'allowOnlyNonPersonalizedAds': False}, 'authed': '0', 'ynet': '0', 'ssl': '1', 'spdy': '0', 'ytee': '0', 'mode': 'normal', 'tpConsent': True, 'site': 'finance', 'adblock': '0', 'bucket': ['my-money-beta-v1', 'yfqsp-ai-onramp-1', 'siphon-article-test', 'fin-nimbus-follow-rec-service-disable', 'prebid-uspubs-pbsts3-test'], 'colo': 'sg3', 'device': 'desktop', 'bot': '0', 'browser': 'chrome', 'app': 'unknown', 'ecma': 'modern', 'environment': 'prod', 'gdpr': False, 'lang': 'en-US', 'dir': 'ltr', 'intl': 'us', 'network': 'broadband', 'os': 'windows nt', 'partner': 'none', 'region': 'US', 'time': 1768999126701, 'tz': 'Asia/Hong_Kong', 'usercountry': 'HK', 'rmp': '0', 'webview': '0', 'feature': ['awsCds', 'disableInterstitialUpsells', 'disableServiceRewrite', 'disableBack2Classic', 'disableYPFTaxArticleDisclosure', 'enable1PVideoTranscript', 'enableAdRefresh20s', 'enableAnalystRatings', 'enableAPIRedisCaching', 'enableArticleCSN', 'enableArticleBodyInjectionSlot', 'enableArticleRecommendedVideoInsertion', 'enableArticleRecommendedVideoInsertionTier34', 'enableBtmStickyTradeNowCheck', 'enableCccBoost', 'enableCGAuthorFeed', 'enableCGEVPlayer', 'enableChartbeat', 'enableChatSupport', 'enableCommunity', 'enableCommunityAppeal', 'enableQSPCommunityService', 'enableCommunityPopularFeed', 'enableCorporateActions', 'enablePersonalFinanceOptimizedStream', 'enableCompare', 'enableContentOfferVertical', 'enableCompareConvertCurrency', 'enableConsentAndGTM', 'enableFeatureEngagementSystem', 'enableCrumbRefresh', 'enableCSN', 'enableCurrencyConverter', 'enableDarkMode', 'enableDidomi', 'enableDockAddToFollowing', 'enableDockPortfolioControl', 'enableDockTopAd', 'enableExperimentalDockModules', 'enableFollow', 'enableEarningsTranscript', 'enableEarningsTranscriptAI', 'enableEntityDiscover', 'enableEntityDiscoverInStream', 'enableHistoricalStockPicks', 'enableHomeNewsStreamNewsletter', 'enableLazyMidCenter2NAds', 'enableLazyQSP', 'enableStreamingNowBar', 'enableLocalSpotIM', 'enableMarketsLeafHeatMap', 'enableMultiQuote', 'enableMyMoneyOptIn', 'enableNeoBasicPFs', 'enableNeoGreen', 'enableNeoHouseCalcPage', 'enableNeoInvestmentIdea', 'enableNeoMortgageCalcPage', 'enableNeoQSPReportsLeaf', 'enableNeoResearchReport', 'enableNewHomeLayout', 'enableNimbusSubNav', 'enableEnhancedScreeners', 'enableOptimizedStreamDesign', 'enableOvernight', 'enablePersonalFinanceNewsletterIntegration', 'enablePersonalFinanceZillowIntegration', 'enablePfPremium', 'enablePfStreaming', 'enablePinholeScreenshotOGForQuote', 'enablePlus', 'enablePolarisSeamlessScrollArticleRecommendations', 'enablePortalStockStory', 'enablePrivateCompany', 'enablePrivateCompanySurvey', 'enableQSP1PNews', 'enableQSPAiAnalystSheet', 'enableQSPAiAnalystSheetChatLatexSupport', 'enableQSPAiAnalystSheetChatWithZipLambda', 'enableQSPAiAnalystSheetOnboardingTooltip', 'enableQSPChartEarnings', 'enableQSPChartNewShading', 'enableQSPChartRangeTooltips', 'enableQSPCryptoLogo', 'enableQSPDynamicLayout2', 'enableQSPEarningsVsRev', 'enableQSPExpandedEarnings', 'enableQSPChartsFiscalYear', 'enableQSPHistoryPlusDownload', 'enableQSPLiveEarnings', 'enableQSPLiveEarningsFeatureCue', 'enableQSPHoldingsCard', 'enableQSPNavIcon', 'enableQSPQuoteHeaderV2', 'enableQSPHeaderRedesign', 'enableQSPAINewsHeadlines', 'enableQSPStockPicks', 'enableQSPStockPicksMF', 'enableQuoteLookup', 'enableRecentQuotes', 'enableResearchHub', 'enableScreenerCustomColumns', 'enableScreenerHeatMap', 'enableScreenersCollapseDock', 'enableScreenersCustomiseResults', 'enableScreenersSpEarnings', 'enableScreenersDownload', 'enableScreenersIndex', 'enableScreenersExchange', 'enableSECFiling', 'enableSkipNav', 'enableSkipToDock', 'enableSkipToNav', 'enableSmartAssetMsgA', 'enableStockPicksTableSort', 'enableStockPicksTableFiltering', 'enableStockStoryPfPage', 'enableTickerAIInsights', 'enableTradeNow', 'enableUpgradeBadgeDesign', 'enableUnifiedContentStream', 'enableVideoInHero', 'enableDockQuoteEventsModule', 'enablePfDetailDockCollapse', 'enablePfPrivateCompany', 'enableHoneyLinks', 'partnerAARP', 'enableFollowedLatestNews', 'enableCGFollowedLatestNews', 'enableStockPicks', 'enableStockPicksCardHome', 'enableStockPicksProduction', 'enableDockModuleDescriptions', 'enableSimpleHeaderCheckout', 'enableDockFooterSettings', 'enableMostPopularCCards', 'enableCreditCardCompare', 'enableCreditCardCompositeId', 'enableGoogleAnalytics', 'disableMarketPsychForStockMarketNews', 'enableTransparentChart', 'disableSustainability', 'enableTransUnionLandingPage', 'conditonallyDisableTopicFollow', 'preWorkspaceSubsHub', 'enableCommunityTxnToken', 'enableNewVideoLivePlacement', 'enableNewsHubModularContent', 'enableTopicModularContent', 'enableCreditCardComparePFArticle', 'enableMortgageCalculatorDirectLink', 'enableCommunityInlineSeeMoreComments', 'enableCompareFeatures', 'enableGenericHeatMap', 'enableQSPIndustryHeatmap', 'enableManageAccounts', 'enableMyMoney', 'enableMyMoneyCreditHistory', 'enableMyMoneySyncAccountsPolling', 'enableYPFCreditFactorDetails'], 'isDebug': False, 'isForScreenshot': False, 'isWebview': False, 'theme': 'auto', 'pnrID': '', 'isError': False, 'gucJurisdiction': 'UA', 'areAdsEnabled': True, 'ccpa': {'warning': '', 'footerSequence': ['terms_and_privacy', 'dashboard'], 'links': {'dashboard': {'url': 'https://guce.yahoo.com/privacy-dashboard?locale=en-US', 'label': 'Privacy Dashboard', 'id': 'privacy-link-dashboard'}, 'terms_and_privacy': {'multiurl': True, 'label': '${terms_link}Terms${end_link} and ${privacy_link}Privacy Policy${end_link}', 'urls': {'terms_link': 'https://guce.yahoo.com/terms?locale=en-US', 'privacy_link': 'https://guce.yahoo.com/privacy-policy?locale=en-US'}, 'ids': {'terms_link': 'privacy-link-terms-link', 'privacy_link': 'privacy-link-privacy-link'}}}}, 'yrid': '56f08c9kn1i7i', 'user': {'age': -2147483648, 'crumb': '8y1gR9PX3tD', 'firstName': None, 'gender': '', 'year': 0}, 'searchCrumb': '6/YmcbgFaqS'}}
                                    '''
                                    json_string = json.dumps(postData_dict, separators=(',', ':'))
                                    encoded_bytes = base64.b64encode(json_string.encode('utf-8'))
                                    postData = encoded_bytes.decode('utf-8')
                                    # todo:snippetCount=remainingCount
                                    '''
                                    eyJwYXlsb2FkIjp7ImdxbFZhcmlhYmxlcyI6eyJ0aWNrZXJTdHJlYW0iOnsicGFnaW5hdGlvbiI6eyJyZXF1ZXN0ZWRDb3VudCI6MjAsImNvbnRlbnRPdmVycmlkZXMiOnsiNjgxZGZjM2ItNjk5Zi0zOTU5LWI3M2YtN2MzNTNlOWIxMzU3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJjMTkwOTA3Ni02MmI2LTNkMzktYTE2OC1iOTY3YWVmNTVlYmIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImI5YTFkNjFiLWE4MzktMzIyZC1iYzg0LTU2OTFmOWRlMWJhMSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYzkzZWQ3YWItM2JhMC0zNThjLThjN2ItOTZjM2JmMjlhNjk0Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiNGQ2MTE0OS0yOTdjLTNmYWQtYjA5Ny05MWI5NTlhNjFkYzMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjdiYjA2OWU3LWJjNTAtM2E3Mi1iODczLTQyYjA4Y2JjNDBmMSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNGFlODEwYjktYTQ2OC0zNTQ0LThlY2UtYTNhYTNmODRlODk4Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIzODU0Yzk1MS1iNWU0LTM2MGUtODg3Mi1jY2NmNmUxMDcxOWQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImRkYzQwOWQ4LWI0MDMtMzJjYS1iMTFhLWQ0ZGVhMTNhYzA2ZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMjE0NjA0YWMtNTliZC0zOTc5LTg2NDUtYzRkY2NhMjJjNjRjIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJlYTc2ZjM1My1iNTJkLTM4MDMtODA2Ny0wZmMzMzYyYTU2YWIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjU2YTE2MzhkLTIwOGEtMzYyYy1iNmMxLTQ0NjZjMGRjMjM4ZiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZWFlNGY5ZTItZDdhYy0zNDc0LTlmNTktY2Q1NmI4MWZmYjQzIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI2ODA1YTBkZi04ZGU3LTM1ZDAtOWE3Ny03ZGM3OGY5ZWMyY2IiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjYxMDUzYTNlLWQ2MGMtMzcwYi05OGZmLWVjZTRlNjVhODQyOCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZGY5OTU4M2EtOTYxYy0zMDY2LWFmNjEtODkyOWMyMjc0ZTU0Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJlYWE2YTNmYi1jM2VkLTNkZTktODdmMC05NDRjNDY5NDRiMTkiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjQ3ZTBlZDU4LTM3YjQtM2UxYy05Mjk3LTZmOWZhODFhYzY1YiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiODE5ZDk3YzQtM2Y1ZS0zNGU0LWFjNWQtZTI0MTc3MTMwZWFiIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI5M2RmNzk4OC02MmJhLTM1OGMtYjA2Ni0yYjBjNjdiODIyMDciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjM3NGMyOTY0LTA2ODAtMzcwZS1hY2E1LTM3OTNhYzBiZjU1OCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNDI1ZTI5ZDgtZmQ0MC0zYzM5LTgxNmUtODE0MGY4YTM1MTkxIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3M2UwZTIzZC0wZmU1LTNiZmYtOWU5YS1lNzdmMzIyMjJjMmYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjI1NTdiYmQ1LTkyMzgtMzkyZi1iNTJhLWM0Yzg1Y2UxMmVlMiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYjc0ZmQ3OTQtNjMzYy0zNzk4LThlYmUtZDBiY2Q0ZjMwZjE2Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJlMDM0Y2I5MC00NzJiLTM2ODQtYjBiYy0xMWExNmE1YmMwN2MiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImI0ZWY5ZTI5LWE4YWUtM2VlMS1iNDViLWIxNzRiYzUwZjY0MyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZmFkZmVkYjUtZTY2Yi0zZTZiLTk0MDgtMWNiZGJiZDM5YWM2Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJmODI1YjQyYS1lNDllLTM5NWItOGRhYS0xZTg4NGJjMDgzODkiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImQyNTJjMWM5LTI2MGEtM2UzMS1hNTJkLTgxNjUxYmUzM2ZhMyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZTM4NmI1YzEtNjg3OS0zYzY2LWI5YzYtY2M1OTQ1ODVlZTZkIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhZDMwYmIyMi1lNzkwLTM2ODgtODczYi04YTcwMTMyZTJlZjQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjRiODFhY2QxLWY1NzgtMzFkYS05YzQyLTE0NzBlMDdmN2QzNiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiOThlMGZjZTQtMzBlZC0zZDRhLWI3MTUtMjBjNTQxNmY3NGRlIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiYmFkMmRlZS03YjVkLTNkOTItOWQ4Mi02YzYxMDM4NWI0YzUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjM3OGM5YTdjLTU5ZTQtMzE2MS05ZTY3LTkzNmMwYzExZDliNSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMGQ5NTI5NTItYWQyNi0zZmQwLWJhYTEtZTBmYWVlNWFiYWI0Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI2YjllOTljNi1mMTU4LTNiYTAtOWU4ZS1jMDczNDQxZTM3ZGUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjA3ODNjNTBlLTIyM2MtM2Q5Ni05Yjk1LTY2NTczYjk3MjljZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMDczMDllMGEtYzU5OC0zMjA2LTk1MjgtNzI5ZTc3NDBkZDQ2Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwMmNiZGJmOC05N2NhLTMxM2ItYjA0Ni0zY2NlMjcxNzk0ZGMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjZhYTViNzI5LTA1MzAtMzZjNy04M2FjLTE2ZGQwYTliODAxNyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYWY4YTZiMDktYjRlMi0zZThiLTliZmUtMjNiOTE3OTFlNGZlIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIxYTRhMmVmMC0wYmRkLTNmYTktYWExMi05MDEyZDRlODMyMTAiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjViYzVhZTJiLTQwMWUtMzIwMC1iOWI2LTExM2YwY2RhZmU4YSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMTQ1YzcwZmItNWMzNi0zM2IyLWE3MTUtYWY4ZWIzNzFkMGU3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiOGExNmFjYS01MDBkLTM3N2MtYjYzYy05NTY4NTJlMGQ3OTEiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjc0MGIyMTg1LTczNDItMzYxMy1iODg1LTQyNDA5NzA2ZWVhOSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMDZmMzBlZjEtMjQ5YS0zN2E2LTg0ZTgtNjU1ODUwZmM5YTQ1Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhOGJhMTdiNC0wNzBjLTNkNWMtOWE3Yi0zYjMyZTVmYWI1NDMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjQ1NjJhMDM4LWNjZWEtMzRkZS1iZDg5LWQxNjRmOWU5MjgxMyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiM2Q1MzMyMDAtOTdlMi0zZWYxLTlmMjctMWU4MzE4N2VhYzhlIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIyNDQ3YmRlZi1jMWI4LTMwODktYjIwZC1mYWQyMjlmNTM5OGYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjZmNGNiZWYzLTE2ZGItMzVlNS05YWVlLTllNTlkOGIxZDdiMiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMzU4MzE3MjMtNTViMC0zMjVmLWE4MjEtMjdhZDg0ODUxNWVhIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJlODA0MjAzNC1lOGIxLTM3NzQtOTNlMC0yZWJlYWQ2M2JjYjQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjkxNWRiNTYxLTYzM2ItM2Y2ZC1iMzUxLWU2YTM0ODJiYmVjYiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZjIwZWE1NmYtNzYwZi0zZDU3LTg4ODMtNTZjOTY2OTNkYTU3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3ZDMzMGI3Mi04Yjk3LTNjMjctOWE0Yi1lNWNmYWNmNzNiOTMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjk4ZTQ0NzVjLTU2ODUtMzczYi1hYjgwLWQ4ZDZmNDY2ZjIxZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMjY4ODJlNjEtMzBkMS0zYWRkLTkwNTUtNTFiODE5OGQxYTdmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3Mjk3ODBlNC1jNDA4LTMyMTEtOTFmMS1hOTcyZWRkMTNmOTUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjk2YjI0NWE0LTY2OTUtMzMyOC1hYjMwLWFhMTBhMzc2Nzk4MCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNDhmNTc0ZDktNGI3OS0zNzY5LWEyNzAtYzA1ZTU2MjJhODU5Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3NmVhMTUyNC03N2JhLTNjNmUtOTc2NC1lZjQ3MzM0YzgxMTQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjdmM2QyMzEzLTdjMDEtM2FlOS05YmNlLTUxOGJhZDcyZTI5NyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZDc0MDFmMDEtOWRjMy0zNjYwLTljNmItYzhiNWU3MTA1YmI1Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI2OWZmMDlkMi1hY2NjLTM4NWItODE1Yy1lMTU2NTVlYzA5ZjYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjU5MTM2YzdkLWMwN2MtMzMzNy1iYjA0LWY1NTdmZmFiNzM1OSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNWVjMzJhNGUtNTkwZi0zZmNkLThiNTEtN2VjODhmNDQ3YzdmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhYzNmMGMxZC00MmFlLTNhMDUtYTIxZi1lYzhmMTA1MGNhYmQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImY4MGIwYmRjLThhZDYtMzhhMC05YjQxLTY4MmM3MTU3MDZhMiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMzdjNTY3ODgtZDljZS0zNWZlLWJmYjUtYTQ0MjNjMTUwMjg1Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwZjM2MzU5OC01NTYzLTNkYjYtOTBlZS04N2U3MTBjMTk1NjMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImUyZWJmZWY2LTUxNjktMzI5NC1hYjZjLWQyZTA3MDE3MzU0MyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNWJkY2I1NjUtZDZiOS0zNjA5LWIzNzktMjA0MjA4MGM5ZmVjIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI1OWZlYWM0ZS04ZTYwLTNmNTMtODYyYy0zNjNjZmQxNzg3ZDciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjNhNjA5NWJhLTlmNjYtMzI3MS04MzE0LWE5NTM2MTU1NWY0NyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMzMwNzM3MDUtYjdhZi0zMmIwLWI4YzItNDdkODI3M2VkN2YzIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwMmUzNTkzZC02NTkzLTM4NmUtYTQyNC1hNmM0OTk0ZjdkOTQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImEzMGJjNDllLWI2MDEtM2JkNy1hYTNkLWE4M2E2OWM3NjMzOSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNDM4NGVjMDQtMTI0NC0zY2QxLTljM2MtM2I4YmJjYWExZmQyIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkNDU5NjNhNy0zOWQ4LTNhY2EtOGRjYS03OWU0OTE0NGM3ODYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjE4Y2RmZDI3LTkxZTItMzM4YS1iYjM2LTNjNjNmN2UyOGY5ZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMjIwNGUxNWUtNDkzMy0zNDhkLWIzZWYtNjdjZDY5YWEyNDQwIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkNWEyOGIxOC00NzFhLTNhYjYtOTBkYS0xZTNmYjFiMGRjNTciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImQ2NjRiNzJjLTcyYjgtM2JkNS05NTBkLTNiZjA4MmRiMGE2YSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNWNiMjU4OGMtM2EwZC0zZDhkLTllMmItMzAzN2Y1NjA0ZjAzIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkMDQyOTQxYy1kOTFhLTM4M2UtYmJmMi00ZTU5ODVmY2IxYzkiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjRhZGU0Mjg5LWY5ZTEtMzdiZS1iYjM3LTI1NWVlZThlYzVlOSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMDEyOTMzYjYtNTJmZi0zNWU5LTgwY2EtOTk2MzVjOGIzNzA5Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI2ZDRhNmIzMy1mNjk5LTMzYzEtODRjZS1jMDQwMTU4NTUzYzkiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjY3MjM1M2IwLTU2NTctMzlhNi04NzIxLTMzYTRjNWFkNTFiMSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYzk2NmIwMTQtNzBkNy0zNjE4LWE4MTUtNzM4ODM4OTA5YjlmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkZjg1NzFiNS02OGNjLTMyN2UtYTEwOC04NzU2OTNhMWFlMDciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImY0Nzk5YTg5LTE3ZDUtMzMzZi05MTY0LTQ4NjdkYjAyYjRhZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMGU2MTRmYmQtYWI2NC0zZDQ0LWI1NWYtODdmZjUzN2MxOTMzIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI4OTUzZjExMS1jMWRmLTNlYmUtODcyNC1lYjUwMmMzNTdjYjIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjM2OWQyNzg1LTU0YTEtMzVkNi1hYjc2LTEyYjg4NTYzODNkNiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNzNhZTg0MTUtOTk3NS0zMWNjLTk0YTYtYTAwZTI2YmEwY2MzIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJjN2JmOWQ5ZS02MTdkLTM1NzYtODY5MC02YTkwYjQzOTVhMDMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjZmNmE5ZjQ4LTk5NGQtMzdkNi1iN2E5LTg4MDAwMjI0YmZlNCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMzE1MGE1ZDUtNjdhMC0zMjlmLTkwNGQtY2U2YzY5OGJjYzg0Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiMmQ2NWQ2NS1lMDY1LTNhMDktYTI1OC0yMzBiMGY5NWY5ZDciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImI3MjlkNzk2LTYwOTAtMzI3Ny04ZDYwLThjOWUyYzc2ZDJmOCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZGJjNzU5YzQtYWFlNy0zZTIyLWJiZTQtNTAwNTlkNDY2MDdmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwY2ZlN2MwOS05YmZiLTM3ZjAtYWU1Zi1hYjZlYTAzMWQ1N2YiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImVhZGU0NmZiLWU4OWEtMzlhMC1iYTI1LTU5MTRlNWEzNzBmNyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiOWFkZmZiNGItYjQwMC0zOTUwLTk5OGMtNzRhNDI4YjEwMDE3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI1YTg4MjljNC04MWRiLTM5MjktYWJjOC02ZjBhNWViNDc0MDUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjE0MGRlNDliLTRiOTgtMzM2Ni1hNTZlLTE1ZTgxY2VmODdiYSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZGQ3Yzg0YjUtY2NiOS0zYzEwLWE1NWUtZDYyNTg2ZTFhNjkxIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkMzI3YTliYy01Y2EzLTNjZWYtOGY5NS1lNTU0NWM3ZjRhM2EiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjZkY2IyMmNkLWI0YzktMzcwOS1iOGJhLTBiMzU1MjJjMWUyNiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZDg2NTg2YjktZTRiNC0zMmZmLTk4M2MtMTFhMjhiNTRmYjJmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJlZjk3ZGVlMC0wNTAwLTM5ZGQtODZhZS0yYTc3ZWRkNzhhODUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImEwMzg4YWI0LTE1NDMtM2Q5Yy05NzNlLWZkNTQ4ZTBmOWVlNyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYzQzZTYwNDUtOGQ4OC0zMTczLThmMDctNmM5MTU2NDBjNzBiIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIzNmI5MTUwNS1mZjdkLTMwMTgtYmJmOS05MGNkNTQ2NzIxZWYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjBmMzY1NTMzLTI5MGItM2FmZC1iMWUxLTlhZDM2ZWU4ZDhiMCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMjU2MDc1YjUtMzUzNS0zYWNmLWJmMmEtYjBkYTI1ZTNhNGI4Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI5ZjQwNjFiOS1hOWM5LTMyMmYtODY1Ny1iNzU4ZDg2MThiM2YiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImZhMzliNjZmLTk0YWEtMzMwYi04NTQ0LWQ1ZWMyY2NkYzcxYSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYzdjOWE3NTctODI3Yy0zYjY4LWIyZmUtMDY5YTU4MGNlMmFhIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIxMzFkOWFhNy0wZjBhLTM3NjQtYTY3ZC05YjI2YTVlYjBiMjciOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjQ3NGIyM2EzLWE4YWYtMzFmNi1iM2I3LTA4ZGI5Y2VhZjU2MSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYjFjYjIxMzgtNmFiNC0zNGU5LTljMGQtNWYwZmQ2ODc3NTI5Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJmNDJmYTM3Zi0wZDk4LTMyN2ItOTQ1Ny01MGZhZmUyZGQzZjMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImIzMTdjM2U3LTg2N2QtMzRkOC1iOWRlLTZhZjg3ODk5NTA2NyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYTA2MDE2OTMtZDlkOC0zYzMwLTg2MjYtYjE0YTY5ZDg5MDRiIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiN2YxMDhhNy02YmNiLTMxZDAtOGVlNi04YjVmNTM2YmIxYWIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjVkNjk3N2I1LTBhYzQtMzg1NS05N2M1LWIwY2I2MTQ0NDBiYyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiM2JiOWNlMGQtY2QyNC0zNzBlLWIzNTMtY2FiY2Y5YzNlMTQ4Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI5MzE0NmNkNy0zZTAwLTM5OGUtODdlYy03ZTQ0YWM2ODJlMjIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjU4NTdjNDA1LTVjZGQtMzE3Ni1hYmY5LTkyYzkxY2EyYzkxZiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZTgxZDM1NzUtZTdiNi0zYzIwLTgwN2YtYWI2MjIxNjg0ODBmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwZDBmNTRlOC1mNGFmLTMzNWItYmE4NC04YTEyYTI0MTNhMDUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImE1ZjFmOGYxLTJjYzYtM2JjYi04YTcxLTNmYjAwNTg1MWI2MCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMDEwMjVmZWEtNTJiNy0zMDU0LTk5ZTgtZTY1MWVjNjVmMTU2Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJiOTM3ZjI5Ny04M2ZiLTNiNTItOWJmZi0xNGRlODk1MTY4ODEiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImI4NjljODZjLTc0NTctMzQ1YS1hYjU5LTE5NjUxMDdlMDBjMSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNWQ4NWMyMGItNmY4OC0zNjQyLWIxN2QtMmE3NTk5MjQ1NGEwIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkNWY2ZTJlMy01NTJlLTM2MzctYjc5OS02ZWMzNzU1NjRmMTYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjBlN2Q4MTNiLTU2ZmItM2VmZC1hNzUwLTYwZmNjYzM1YWY5NSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiN2ExYTNjYWEtMWU4OC0zNDU4LWEyZTUtNzFjZWQyZmYyYWVmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIzYTU4ZWVmNi02OTYxLTMzYjgtOTQ4NC01ODQ3MWM0OWI2ZDUiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjJlNWMyOThlLTkwNTMtMzBhMy1hNGU0LTc5MGRkYTQwMTM0OCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNzU0YTlkN2YtYTk5Yy0zNTc5LWI2MGMtYzJhY2NmYjYwMzI2Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhYTM5M2U2OS0xNTA5LTMxNTQtYmQ4Mi1kZGIxZjhlYTJlOWIiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImRiZWYwYTg2LWRhMDUtM2FhMC1hYTZjLWJiMTg1Nzk3YTY2YiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZmE2M2QzNWYtNGU2YS0zZmZjLTkzMzgtMmVkN2MzYzQ1MDVlIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJkYTk3Zjk5OC0xNGFhLTM4Y2EtYWU2Zi01OWQzMzk5NWZjZWEiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImY5NzM1ZWZlLTg0MWItMzc0Ny05YzE4LTIxNDYzYTc5MmFlZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiYzNhZTRjYjktMDJhOC0zNGE5LWIzYmEtZDNjMzgwODljYmE3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI2MjMzMWNiYS0yYTdhLTNhYjYtODI0Yy1lM2ExZTI2MGRiODEiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImE4OGYzOTAyLTQwYWQtMzJlYy1hMDY5LTllMzY1OGFlMmYyMyI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMTY5MzhlMDgtNmI3Yy0zOWI0LTg3MzgtNTAxODFkODYxNzYyIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3MjllNWI4OS0xYTg3LTNhOGUtODBlZi00NDVhNDEyZDk0ODYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjNmNjRjNDcxLWNiZmEtMzVhMi1hMWEwLTY1NjM2MDdjMDhmYiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiY2FhMTAwNzAtNzRiOC0zNTFjLWJiNzktNmVjNTkxNmE0ZjJmIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIwY2RkMDVmOC05NWFjLTNjN2ItYWY4MS05ZjE4Y2U4NmZlMDkiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImFlNGUzZDM2LWNjZTgtM2IxMC1hMTY5LTVhNjRlNmJiMGZmZCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNGQyYjMzYmItMDg1Ny0zNTMwLWIzMmMtMzY5NTU4ZjA4NWZhIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhOTMwMjRmMi1iOWE1LTNkODctYThlNC03ZWE2Y2NkOTdlYTgiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImMxYzQ5ZTk1LThlNzAtMzI3ZS1iMzNlLWVhMDIwOWMxNmU4NSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiNzg2NjRhZTEtZjUzNi0zYTEzLTk4NTctZWE1YzJkODc1ZDQyIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3OWI2ZjRlOC04MTY5LTMxMGItYTUzMC03YzI5ZDE1ZTNmMDQiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjFjOWFmZGM0LTJhYzItM2U2ZS04NmQxLTkwNTFiZTdjZTA3NCI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMmU0Y2ZmMzEtYzM0Yi0zNWRiLWIwOGYtZTkwYzBmZWI2Yjk1Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI3NGY2MTA4OC01NDc1LTNmYmItYWZhNy0wZWQ1NjE1MWFlOWMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjVlMTI3YWEyLTE0MzUtMzkyNS1hNGY3LThhN2Q1YjMxODU4NSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiZGNlNGM1MzgtNzE0OC0zMTk2LWIyNDUtMzI5ZWQyMmU3MzYwIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCJhN2I1NzU4NS04MDBmLTMwZDYtYTM5Yy1hYmJhNGYwYTE0NTYiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sIjNjODVjZDcyLTAzNWYtM2UzMy1hMDk2LTQxOGYyZmZjMDJlMSI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiMzdjNzkzNmMtMTBmYy0zNTBhLWIwOGYtMjI1NjdkMjMyYjFlIjp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCIxNDcwNmU5OC0wNjFjLTMxZGMtODQ4OS0yMjIwNDY2ZDVkYzMiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImU1NTcxZWRmLTQ5ZjEtM2NkOS05OWU4LWZjNTFkYjFmZTRhYiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfSwiY2M2YjIwOWYtZTRiYi0zMTc0LWIwYzktOWVkZmFjMWM5ZDI3Ijp7Imxpc3QiOiI5ODE1ZTQwMC1jNWZkLTExZTktOWZmZi00MGQ2MGMxMWIwYTEiLCJlZGl0b3JzUGljayI6ZmFsc2V9LCI0MjQ5MWJhOC0wNmI2LTNlZTQtYjNhOS04ZDgxYjI1ZGRlZjgiOnsibGlzdCI6Ijk4MTVlNDAwLWM1ZmQtMTFlOS05ZmZmLTQwZDYwYzExYjBhMSIsImVkaXRvcnNQaWNrIjpmYWxzZX0sImQ3NGU4Yjc1LTlhMDktM2U2Yi1iNWVlLWE4NzgzOWEzNzIzZiI6eyJsaXN0IjoiOTgxNWU0MDAtYzVmZC0xMWU5LTlmZmYtNDBkNjBjMTFiMGExIiwiZWRpdG9yc1BpY2siOmZhbHNlfX0sInJlbWFpbmluZ0NvdW50IjoxODAsInV1aWRzIjoiNWNiMjU4OGMtM2EwZC0zZDhkLTllMmItMzAzN2Y1NjA0ZjAzOlNUT1JZLDlmNDA2MWI5LWE5YzktMzIyZi04NjU3LWI3NThkODYxOGIzZjpTVE9SWSwzZDUzMzIwMC05N2UyLTNlZjEtOWYyNy0xZTgzMTg3ZWFjOGU6U1RPUlksYjhhMTZhY2EtNTAwZC0zNzdjLWI2M2MtOTU2ODUyZTBkNzkxOlNUT1JZLGI3ZjEwOGE3LTZiY2ItMzFkMC04ZWU2LThiNWY1MzZiYjFhYjpTVE9SWSxlZjk3ZGVlMC0wNTAwLTM5ZGQtODZhZS0yYTc3ZWRkNzhhODU6U1RPUlksNjgxZGZjM2ItNjk5Zi0zOTU5LWI3M2YtN2MzNTNlOWIxMzU3OlNUT1JZLGM3YzlhNzU3LTgyN2MtM2I2OC1iMmZlLTA2OWE1ODBjZTJhYTpTVE9SWSxkMDQyOTQxYy1kOTFhLTM4M2UtYmJmMi00ZTU5ODVmY2IxYzk6U1RPUlksZDY2NGI3MmMtNzJiOC0zYmQ1LTk1MGQtM2JmMDgyZGIwYTZhOlNUT1JZLDdmM2QyMzEzLTdjMDEtM2FlOS05YmNlLTUxOGJhZDcyZTI5NzpTVE9SWSxlYWRlNDZmYi1lODlhLTM5YTAtYmEyNS01OTE0ZTVhMzcwZjc6U1RPUlksOWFkZmZiNGItYjQwMC0zOTUwLTk5OGMtNzRhNDI4YjEwMDE3OlNUT1JZLDU4NTdjNDA1LTVjZGQtMzE3Ni1hYmY5LTkyYzkxY2EyYzkxZjpTVE9SWSw2OWZmMDlkMi1hY2NjLTM4NWItODE1Yy1lMTU2NTVlYzA5ZjY6U1RPUlksYjlhMWQ2MWItYTgzOS0zMjJkLWJjODQtNTY5MWY5ZGUxYmExOlNUT1JZLDBmMzY1NTMzLTI5MGItM2FmZC1iMWUxLTlhZDM2ZWU4ZDhiMDpTVE9SWSxhMDM4OGFiNC0xNTQzLTNkOWMtOTczZS1mZDU0OGUwZjllZTc6U1RPUlksY2FhMTAwNzAtNzRiOC0zNTFjLWJiNzktNmVjNTkxNmE0ZjJmOlNUT1JZLGVhNzZmMzUzLWI1MmQtMzgwMy04MDY3LTBmYzMzNjJhNTZhYjpTVE9SWSxkNWY2ZTJlMy01NTJlLTM2MzctYjc5OS02ZWMzNzU1NjRmMTY6U1RPUlksMTMxZDlhYTctMGYwYS0zNzY0LWE2N2QtOWIyNmE1ZWIwYjI3OlNUT1JZLGEwNjAxNjkzLWQ5ZDgtM2MzMC04NjI2LWIxNGE2OWQ4OTA0YjpTVE9SWSxhZDMwYmIyMi1lNzkwLTM2ODgtODczYi04YTcwMTMyZTJlZjQ6U1RPUlksNmQ0YTZiMzMtZjY5OS0zM2MxLTg0Y2UtYzA0MDE1ODU1M2M5OlNUT1JZLDMxNTBhNWQ1LTY3YTAtMzI5Zi05MDRkLWNlNmM2OThiY2M4NDpTVE9SWSw2ZjRjYmVmMy0xNmRiLTM1ZTUtOWFlZS05ZTU5ZDhiMWQ3YjI6U1RPUlksNzI5ZTViODktMWE4Ny0zYThlLTgwZWYtNDQ1YTQxMmQ5NDg2OlNUT1JZLGJiYWQyZGVlLTdiNWQtM2Q5Mi05ZDgyLTZjNjEwMzg1YjRjNTpTVE9SWSxkZGM0MDlkOC1iNDAzLTMyY2EtYjExYS1kNGRlYTEzYWMwNmQ6U1RPUlksYjRkNjExNDktMjk3Yy0zZmFkLWIwOTctOTFiOTU5YTYxZGMzOlNUT1JZLDQ3NGIyM2EzLWE4YWYtMzFmNi1iM2I3LTA4ZGI5Y2VhZjU2MTpTVE9SWSw3YmIwNjllNy1iYzUwLTNhNzItYjg3My00MmIwOGNiYzQwZjE6U1RPUlksZDQ1OTYzYTctMzlkOC0zYWNhLThkY2EtNzllNDkxNDRjNzg2OlNUT1JZLGMzYWU0Y2I5LTAyYTgtMzRhOS1iM2JhLWQzYzM4MDg5Y2JhNzpTVE9SWSwzMzA3MzcwNS1iN2FmLTMyYjAtYjhjMi00N2Q4MjczZWQ3ZjM6U1RPUlksYjFjYjIxMzgtNmFiNC0zNGU5LTljMGQtNWYwZmQ2ODc3NTI5OlNUT1JZLDVlMTI3YWEyLTE0MzUtMzkyNS1hNGY3LThhN2Q1YjMxODU4NTpTVE9SWSxjOTY2YjAxNC03MGQ3LTM2MTgtYTgxNS03Mzg4Mzg5MDliOWY6U1RPUlksMjQ0N2JkZWYtYzFiOC0zMDg5LWIyMGQtZmFkMjI5ZjUzOThmOlNUT1JZLGY4MjViNDJhLWU0OWUtMzk1Yi04ZGFhLTFlODg0YmMwODM4OTpTVE9SWSxiNzI5ZDc5Ni02MDkwLTMyNzctOGQ2MC04YzllMmM3NmQyZjg6U1RPUlksMDc4M2M1MGUtMjIzYy0zZDk2LTliOTUtNjY1NzNiOTcyOWNkOlNUT1JZLGFjM2YwYzFkLTQyYWUtM2EwNS1hMjFmLWVjOGYxMDUwY2FiZDpTVE9SWSw3NmVhMTUyNC03N2JhLTNjNmUtOTc2NC1lZjQ3MzM0YzgxMTQ6U1RPUlksMzU4MzE3MjMtNTViMC0zMjVmLWE4MjEtMjdhZDg0ODUxNWVhOlNUT1JZLDNiYjljZTBkLWNkMjQtMzcwZS1iMzUzLWNhYmNmOWMzZTE0ODpTVE9SWSwwMTI5MzNiNi01MmZmLTM1ZTktODBjYS05OTYzNWM4YjM3MDk6U1RPUlksZGJjNzU5YzQtYWFlNy0zZTIyLWJiZTQtNTAwNTlkNDY2MDdmOlNUT1JZLGQyNTJjMWM5LTI2MGEtM2UzMS1hNTJkLTgxNjUxYmUzM2ZhMzpTVE9SWSw2YWE1YjcyOS0wNTMwLTM2YzctODNhYy0xNmRkMGE5YjgwMTc6U1RPUlksZDMyN2E5YmMtNWNhMy0zY2VmLThmOTUtZTU1NDVjN2Y0YTNhOlNUT1JZLGFlNGUzZDM2LWNjZTgtM2IxMC1hMTY5LTVhNjRlNmJiMGZmZDpTVE9SWSwxOGNkZmQyNy05MWUyLTMzOGEtYmIzNi0zYzYzZjdlMjhmOWQ6U1RPUlksMTQ3MDZlOTgtMDYxYy0zMWRjLTg0ODktMjIyMDQ2NmQ1ZGMzOlNUT1JZLDNhNThlZWY2LTY5NjEtMzNiOC05NDg0LTU4NDcxYzQ5YjZkNTpTVE9SWSw2MjMzMWNiYS0yYTdhLTNhYjYtODI0Yy1lM2ExZTI2MGRiODE6U1RPUlksMGYzNjM1OTgtNTU2My0zZGI2LTkwZWUtODdlNzEwYzE5NTYzOlNUT1JZLGY0MmZhMzdmLTBkOTgtMzI3Yi05NDU3LTUwZmFmZTJkZDNmMzpTVE9SWSwwMTAyNWZlYS01MmI3LTMwNTQtOTllOC1lNjUxZWM2NWYxNTY6U1RPUlksMzc4YzlhN2MtNTllNC0zMTYxLTllNjctOTM2YzBjMTFkOWI1OlNUT1JZLGU1NTcxZWRmLTQ5ZjEtM2NkOS05OWU4LWZjNTFkYjFmZTRhYjpTVE9SWSxjMTkwOTA3Ni02MmI2LTNkMzktYTE2OC1iOTY3YWVmNTVlYmI6U1RPUlksZWFlNGY5ZTItZDdhYy0zNDc0LTlmNTktY2Q1NmI4MWZmYjQzOlNUT1JZLGU4MWQzNTc1LWU3YjYtM2MyMC04MDdmLWFiNjIyMTY4NDgwZjpTVE9SWSxjNDNlNjA0NS04ZDg4LTMxNzMtOGYwNy02YzkxNTY0MGM3MGI6U1RPUlksOTMxNDZjZDctM2UwMC0zOThlLTg3ZWMtN2U0NGFjNjgyZTIyOlNUT1JZLGQ1YTI4YjE4LTQ3MWEtM2FiNi05MGRhLTFlM2ZiMWIwZGM1NzpTVE9SWSw3NTRhOWQ3Zi1hOTljLTM1NzktYjYwYy1jMmFjY2ZiNjAzMjY6U1RPUlksM2M4NWNkNzItMDM1Zi0zZTMzLWEwOTYtNDE4ZjJmZmMwMmUxOlNUT1JZLDQyNDkxYmE4LTA2YjYtM2VlNC1iM2E5LThkODFiMjVkZGVmODpTVE9SWSw0MjVlMjlkOC1mZDQwLTNjMzktODE2ZS04MTQwZjhhMzUxOTE6U1RPUlksNzliNmY0ZTgtODE2OS0zMTBiLWE1MzAtN2MyOWQxNWUzZjA0OlNUT1JZLGMxYzQ5ZTk1LThlNzAtMzI3ZS1iMzNlLWVhMDIwOWMxNmU4NTpTVE9SWSw0YjgxYWNkMS1mNTc4LTMxZGEtOWM0Mi0xNDcwZTA3ZjdkMzY6U1RPUlksMGQ5NTI5NTItYWQyNi0zZmQwLWJhYTEtZTBmYWVlNWFiYWI0OlNUT1JZLDIyMDRlMTVlLTQ5MzMtMzQ4ZC1iM2VmLTY3Y2Q2OWFhMjQ0MDpTVE9SWSwyNTYwNzViNS0zNTM1LTNhY2YtYmYyYS1iMGRhMjVlM2E0Yjg6U1RPUlksNjEwNTNhM2UtZDYwYy0zNzBiLTk4ZmYtZWNlNGU2NWE4NDI4OlNUT1JZLGRiZWYwYTg2LWRhMDUtM2FhMC1hYTZjLWJiMTg1Nzk3YTY2YjpTVE9SWSw4MTlkOTdjNC0zZjVlLTM0ZTQtYWM1ZC1lMjQxNzcxMzBlYWI6U1RPUlksNmI5ZTk5YzYtZjE1OC0zYmEwLTllOGUtYzA3MzQ0MWUzN2RlOlNUT1JZLGE3YjU3NTg1LTgwMGYtMzBkNi1hMzljLWFiYmE0ZjBhMTQ1NjpTVE9SWSxkYTk3Zjk5OC0xNGFhLTM4Y2EtYWU2Zi01OWQzMzk5NWZjZWE6U1RPUlksODk1M2YxMTEtYzFkZi0zZWJlLTg3MjQtZWI1MDJjMzU3Y2IyOlNUT1JZLDk2YjI0NWE0LTY2OTUtMzMyOC1hYjMwLWFhMTBhMzc2Nzk4MDpTVE9SWSxlMmViZmVmNi01MTY5LTMyOTQtYWI2Yy1kMmUwNzAxNzM1NDM6U1RPUlksNzI5NzgwZTQtYzQwOC0zMjExLTkxZjEtYTk3MmVkZDEzZjk1OlNUT1JZLDY4MDVhMGRmLThkZTctMzVkMC05YTc3LTdkYzc4ZjllYzJjYjpTVE9SWSxkZDdjODRiNS1jY2I5LTNjMTAtYTU1ZS1kNjI1ODZlMWE2OTE6U1RPUlksMmU1YzI5OGUtOTA1My0zMGEzLWE0ZTQtNzkwZGRhNDAxMzQ4OlNUT1JZLDNhNjA5NWJhLTlmNjYtMzI3MS04MzE0LWE5NTM2MTU1NWY0NzpTVE9SWSw1OTEzNmM3ZC1jMDdjLTMzMzctYmIwNC1mNTU3ZmZhYjczNTk6U1RPUlksYjRlZjllMjktYThhZS0zZWUxLWI0NWItYjE3NGJjNTBmNjQzOlNUT1JZLGE4OGYzOTAyLTQwYWQtMzJlYy1hMDY5LTllMzY1OGFlMmYyMzpTVE9SWSwwZTdkODEzYi01NmZiLTNlZmQtYTc1MC02MGZjY2MzNWFmOTU6U1RPUlksNTZhMTYzOGQtMjA4YS0zNjJjLWI2YzEtNDQ2NmMwZGMyMzhmOlNUT1JZLGRmOTk1ODNhLTk2MWMtMzA2Ni1hZjYxLTg5MjljMjI3NGU1NDpTVE9SWSxmNDc5OWE4OS0xN2Q1LTMzM2YtOTE2NC00ODY3ZGIwMmI0YWQ6U1RPUlksZjgwYjBiZGMtOGFkNi0zOGEwLTliNDEtNjgyYzcxNTcwNmEyOlNUT1JZLDE2OTM4ZTA4LTZiN2MtMzliNC04NzM4LTUwMTgxZDg2MTc2MjpTVE9SWSwxYzlhZmRjNC0yYWMyLTNlNmUtODZkMS05MDUxYmU3Y2UwNzQ6U1RPUlksN2ExYTNjYWEtMWU4OC0zNDU4LWEyZTUtNzFjZWQyZmYyYWVmOlNUT1JZLDViYzVhZTJiLTQwMWUtMzIwMC1iOWI2LTExM2YwY2RhZmU4YTpTVE9SWSxkY2U0YzUzOC03MTQ4LTMxOTYtYjI0NS0zMjllZDIyZTczNjA6U1RPUlksMDczMDllMGEtYzU5OC0zMjA2LTk1MjgtNzI5ZTc3NDBkZDQ2OlNUT1JZLGRmODU3MWI1LTY4Y2MtMzI3ZS1hMTA4LTg3NTY5M2ExYWUwNzpTVE9SWSw1ZDY5NzdiNS0wYWM0LTM4NTUtOTdjNS1iMGNiNjE0NDQwYmM6U1RPUlksNWE4ODI5YzQtODFkYi0zOTI5LWFiYzgtNmYwYTVlYjQ3NDA1OlNUT1JZLGZhNjNkMzVmLTRlNmEtM2ZmYy05MzM4LTJlZDdjM2M0NTA1ZTpTVE9SWSwwZDBmNTRlOC1mNGFmLTMzNWItYmE4NC04YTEyYTI0MTNhMDU6U1RPUlksYThiYTE3YjQtMDcwYy0zZDVjLTlhN2ItM2IzMmU1ZmFiNTQzOlNUT1JZLGI4NjljODZjLTc0NTctMzQ1YS1hYjU5LTE5NjUxMDdlMDBjMTpTVE9SWSw2ZGNiMjJjZC1iNGM5LTM3MDktYjhiYS0wYjM1NTIyYzFlMjY6U1RPUlksZWFhNmEzZmItYzNlZC0zZGU5LTg3ZjAtOTQ0YzQ2OTQ0YjE5OlNUT1JZLGNjNmIyMDlmLWU0YmItMzE3NC1iMGM5LTllZGZhYzFjOWQyNzpTVE9SWSwzNmI5MTUwNS1mZjdkLTMwMTgtYmJmOS05MGNkNTQ2NzIxZWY6U1RPUlksOTE1ZGI1NjEtNjMzYi0zZjZkLWIzNTEtZTZhMzQ4MmJiZWNiOlNUT1JZLGM3YmY5ZDllLTYxN2QtMzU3Ni04NjkwLTZhOTBiNDM5NWEwMzpTVE9SWSwzNzRjMjk2NC0wNjgwLTM3MGUtYWNhNS0zNzkzYWMwYmY1NTg6U1RPUlksMDZmMzBlZjEtMjQ5YS0zN2E2LTg0ZTgtNjU1ODUwZmM5YTQ1OlNUT1JZLGI5MzdmMjk3LTgzZmItM2I1Mi05YmZmLTE0ZGU4OTUxNjg4MTpTVE9SWSwyMTQ2MDRhYy01OWJkLTM5NzktODY0NS1jNGRjY2EyMmM2NGM6U1RPUlksNGFlODEwYjktYTQ2OC0zNTQ0LThlY2UtYTNhYTNmODRlODk4OlNUT1JZLDViZGNiNTY1LWQ2YjktMzYwOS1iMzc5LTIwNDIwODBjOWZlYzpTVE9SWSw5OGUwZmNlNC0zMGVkLTNkNGEtYjcxNS0yMGM1NDE2Zjc0ZGU6U1RPUlksMDJjYmRiZjgtOTdjYS0zMTNiLWIwNDYtM2NjZTI3MTc5NGRjOlNUT1JZLDBjZmU3YzA5LTliZmItMzdmMC1hZTVmLWFiNmVhMDMxZDU3ZjpTVE9SWSw1ZWMzMmE0ZS01OTBmLTNmY2QtOGI1MS03ZWM4OGY0NDdjN2Y6U1RPUlksMTQ1YzcwZmItNWMzNi0zM2IyLWE3MTUtYWY4ZWIzNzFkMGU3OlNUT1JZLDc0ZjYxMDg4LTU0NzUtM2ZiYi1hZmE3LTBlZDU2MTUxYWU5YzpTVE9SWSw3ODY2NGFlMS1mNTM2LTNhMTMtOTg1Ny1lYTVjMmQ4NzVkNDI6U1RPUlksZjIwZWE1NmYtNzYwZi0zZDU3LTg4ODMtNTZjOTY2OTNkYTU3OlNUT1JZLGU4MDQyMDM0LWU4YjEtMzc3NC05M2UwLTJlYmVhZDYzYmNiNDpTVE9SWSw3ZDMzMGI3Mi04Yjk3LTNjMjctOWE0Yi1lNWNmYWNmNzNiOTM6U1RPUlksMzg1NGM5NTEtYjVlNC0zNjBlLTg4NzItY2NjZjZlMTA3MTlkOlNUT1JZLGQ3NDAxZjAxLTlkYzMtMzY2MC05YzZiLWM4YjVlNzEwNWJiNTpTVE9SWSxhZjhhNmIwOS1iNGUyLTNlOGItOWJmZS0yM2I5MTc5MWU0ZmU6U1RPUlksNzQwYjIxODUtNzM0Mi0zNjEzLWI4ODUtNDI0MDk3MDZlZWE5OlNUT1JZLDBjZGQwNWY4LTk1YWMtM2M3Yi1hZjgxLTlmMThjZTg2ZmUwOTpTVE9SWSw0NTYyYTAzOC1jY2VhLTM0ZGUtYmQ4OS1kMTY0ZjllOTI4MTM6U1RPUlksYWEzOTNlNjktMTUwOS0zMTU0LWJkODItZGRiMWY4ZWEyZTliOlNUT1JZLDU5ZmVhYzRlLThlNjAtM2Y1My04NjJjLTM2M2NmZDE3ODdkNzpTVE9SWSxjOTNlZDdhYi0zYmEwLTM1OGMtOGM3Yi05NmMzYmYyOWE2OTQ6U1RPUlksNDM4NGVjMDQtMTI0NC0zY2QxLTljM2MtM2I4YmJjYWExZmQyOlNUT1JZLDM2OWQyNzg1LTU0YTEtMzVkNi1hYjc2LTEyYjg4NTYzODNkNjpTVE9SWSxiMmQ2NWQ2NS1lMDY1LTNhMDktYTI1OC0yMzBiMGY5NWY5ZDc6U1RPUlksNGQyYjMzYmItMDg1Ny0zNTMwLWIzMmMtMzY5NTU4ZjA4NWZhOlNUT1JZLDI1NTdiYmQ1LTkyMzgtMzkyZi1iNTJhLWM0Yzg1Y2UxMmVlMjpTVE9SWSwwMmUzNTkzZC02NTkzLTM4NmUtYTQyNC1hNmM0OTk0ZjdkOTQ6U1RPUlksZmFkZmVkYjUtZTY2Yi0zZTZiLTk0MDgtMWNiZGJiZDM5YWM2OlNUT1JZLDI2ODgyZTYxLTMwZDEtM2FkZC05MDU1LTUxYjgxOThkMWE3ZjpTVE9SWSw0N2UwZWQ1OC0zN2I0LTNlMWMtOTI5Ny02ZjlmYTgxYWM2NWI6U1RPUlksYjc0ZmQ3OTQtNjMzYy0zNzk4LThlYmUtZDBiY2Q0ZjMwZjE2OlNUT1JZLDM3YzU2Nzg4LWQ5Y2UtMzVmZS1iZmI1LWE0NDIzYzE1MDI4NTpTVE9SWSw2NzIzNTNiMC01NjU3LTM5YTYtODcyMS0zM2E0YzVhZDUxYjE6U1RPUlksOThlNDQ3NWMtNTY4NS0zNzNiLWFiODAtZDhkNmY0NjZmMjFkOlNUT1JZLGQ4NjU4NmI5LWU0YjQtMzJmZi05ODNjLTExYTI4YjU0ZmIyZjpTVE9SWSw0YWRlNDI4OS1mOWUxLTM3YmUtYmIzNy0yNTVlZWU4ZWM1ZTk6U1RPUlksYTMwYmM0OWUtYjYwMS0zYmQ3LWFhM2QtYTgzYTY5Yzc2MzM5OlNUT1JZLGUzODZiNWMxLTY4NzktM2M2Ni1iOWM2LWNjNTk0NTg1ZWU2ZDpTVE9SWSw5M2RmNzk4OC02MmJhLTM1OGMtYjA2Ni0yYjBjNjdiODIyMDc6U1RPUlksZTAzNGNiOTAtNDcyYi0zNjg0LWIwYmMtMTFhMTZhNWJjMDdjOlNUT1JZLGY5NzM1ZWZlLTg0MWItMzc0Ny05YzE4LTIxNDYzYTc5MmFlZDpTVE9SWSwzZjY0YzQ3MS1jYmZhLTM1YTItYTFhMC02NTYzNjA3YzA4ZmI6U1RPUlksNzNhZTg0MTUtOTk3NS0zMWNjLTk0YTYtYTAwZTI2YmEwY2MzOlNUT1JZLDVkODVjMjBiLTZmODgtMzY0Mi1iMTdkLTJhNzU5OTI0NTRhMDpTVE9SWSxiMzE3YzNlNy04NjdkLTM0ZDgtYjlkZS02YWY4Nzg5OTUwNjc6U1RPUlksMGU2MTRmYmQtYWI2NC0zZDQ0LWI1NWYtODdmZjUzN2MxOTMzOlNUT1JZLGQ3NGU4Yjc1LTlhMDktM2U2Yi1iNWVlLWE4NzgzOWEzNzIzZjpTVE9SWSw3M2UwZTIzZC0wZmU1LTNiZmYtOWU5YS1lNzdmMzIyMjJjMmY6U1RPUlksMWE0YTJlZjAtMGJkZC0zZmE5LWFhMTItOTAxMmQ0ZTgzMjEwOlNUT1JZLDJlNGNmZjMxLWMzNGItMzVkYi1iMDhmLWU5MGMwZmViNmI5NTpTVE9SWSxhNWYxZjhmMS0yY2M2LTNiY2ItOGE3MS0zZmIwMDU4NTFiNjA6U1RPUlksYTkzMDI0ZjItYjlhNS0zZDg3LWE4ZTQtN2VhNmNjZDk3ZWE4OlNUT1JZLGZhMzliNjZmLTk0YWEtMzMwYi04NTQ0LWQ1ZWMyY2NkYzcxYTpTVE9SWSw2ZjZhOWY0OC05OTRkLTM3ZDYtYjdhOS04ODAwMDIyNGJmZTQ6U1RPUlksMTQwZGU0OWItNGI5OC0zMzY2LWE1NmUtMTVlODFjZWY4N2JhOlNUT1JZLDQ4ZjU3NGQ5LTRiNzktMzc2OS1hMjcwLWMwNWU1NjIyYTg1OTpTVE9SWSwzN2M3OTM2Yy0xMGZjLTM1MGEtYjA4Zi0yMjU2N2QyMzJiMWU6U1RPUlkifX19fSwic2VydmljZUNvbmZpZyI6eyJjb3VudCI6MjUwLCJpbWFnZVRhZ3MiOlsiMTY4eDEyNnwxfDgwIiwiMTY4eDEyNnwyfDgwIl0sInRodW1ibmFpbFNpemVzIjpbIjE3MHgxMjgiXSwic3BhY2VJZCI6Ijk1OTkzNjM5Iiwic25pcHBldENvdW50IjoxODAsInMiOlsiV1BTLk1VIl19LCJzZXNzaW9uIjp7ImNvbnNlbnQiOnsiYWxsb3dDb250ZW50UGVyc29uYWxpemF0aW9uIjp0cnVlLCJhbGxvd0Nyb3NzRGV2aWNlTWFwcGluZyI6dHJ1ZSwiYWxsb3dGaXJzdFBhcnR5QWRzIjp0cnVlLCJhbGxvd1NlbGxQZXJzb25hbEluZm8iOnRydWUsImNhbkVtYmVkVGhpcmRQYXJ0eUNvbnRlbnQiOnRydWUsImNhblNlbGwiOnRydWUsImNvbnNlbnRlZFZlbmRvcnMiOltdLCJhbGxvd0FkcyI6dHJ1ZSwiYWxsb3dPbmx5TGltaXRlZEFkcyI6ZmFsc2UsInJlamVjdGVkQWxsQ29uc2VudCI6ZmFsc2UsImFsbG93T25seU5vblBlcnNvbmFsaXplZEFkcyI6ZmFsc2V9LCJhdXRoZWQiOiIwIiwieW5ldCI6IjAiLCJzc2wiOiIxIiwic3BkeSI6IjAiLCJ5dGVlIjoiMCIsIm1vZGUiOiJub3JtYWwiLCJ0cENvbnNlbnQiOnRydWUsInNpdGUiOiJmaW5hbmNlIiwiYWRibG9jayI6IjAiLCJidWNrZXQiOlsibXktbW9uZXktYmV0YS12MSIsInlmcXNwLWFpLW9ucmFtcC0xIiwic2lwaG9uLWFydGljbGUtdGVzdCIsImZpbi1uaW1idXMtZm9sbG93LXJlYy1zZXJ2aWNlLWRpc2FibGUiLCJwcmViaWQtdXNwdWJzLXBic3RzMy10ZXN0Il0sImNvbG8iOiJncTEiLCJkZXZpY2UiOiJkZXNrdG9wIiwiYm90IjoiMCIsImJyb3dzZXIiOiJjaHJvbWUiLCJhcHAiOiJ1bmtub3duIiwiZWNtYSI6Im1vZGVybiIsImVudmlyb25tZW50IjoicHJvZCIsImdkcHIiOmZhbHNlLCJsYW5nIjoiZW4tVVMiLCJkaXIiOiJsdHIiLCJpbnRsIjoidXMiLCJuZXR3b3JrIjoiYnJvYWRiYW5kIiwib3MiOiJ3aW5kb3dzIG50IiwicGFydG5lciI6Im5vbmUiLCJyZWdpb24iOiJVUyIsInRpbWUiOjE3Njg5OTk2NDg0NjAsInR6IjoiQXNpYS9Ib25nX0tvbmciLCJ1c2VyY291bnRyeSI6IkhLIiwicm1wIjoiMCIsIndlYnZpZXciOiIwIiwiZmVhdHVyZSI6WyJhd3NDZHMiLCJkaXNhYmxlSW50ZXJzdGl0aWFsVXBzZWxscyIsImRpc2FibGVTZXJ2aWNlUmV3cml0ZSIsImRpc2FibGVCYWNrMkNsYXNzaWMiLCJkaXNhYmxlWVBGVGF4QXJ0aWNsZURpc2Nsb3N1cmUiLCJlbmFibGUxUFZpZGVvVHJhbnNjcmlwdCIsImVuYWJsZUFkUmVmcmVzaDIwcyIsImVuYWJsZUFuYWx5c3RSYXRpbmdzIiwiZW5hYmxlQVBJUmVkaXNDYWNoaW5nIiwiZW5hYmxlQXJ0aWNsZUNTTiIsImVuYWJsZUFydGljbGVCb2R5SW5qZWN0aW9uU2xvdCIsImVuYWJsZUFydGljbGVSZWNvbW1lbmRlZFZpZGVvSW5zZXJ0aW9uIiwiZW5hYmxlQXJ0aWNsZVJlY29tbWVuZGVkVmlkZW9JbnNlcnRpb25UaWVyMzQiLCJlbmFibGVCdG1TdGlja3lUcmFkZU5vd0NoZWNrIiwiZW5hYmxlQ2NjQm9vc3QiLCJlbmFibGVDR0F1dGhvckZlZWQiLCJlbmFibGVDR0VWUGxheWVyIiwiZW5hYmxlQ2hhcnRiZWF0IiwiZW5hYmxlQ2hhdFN1cHBvcnQiLCJlbmFibGVDb21tdW5pdHkiLCJlbmFibGVDb21tdW5pdHlBcHBlYWwiLCJlbmFibGVRU1BDb21tdW5pdHlTZXJ2aWNlIiwiZW5hYmxlQ29tbXVuaXR5UG9wdWxhckZlZWQiLCJlbmFibGVDb3Jwb3JhdGVBY3Rpb25zIiwiZW5hYmxlUGVyc29uYWxGaW5hbmNlT3B0aW1pemVkU3RyZWFtIiwiZW5hYmxlQ29tcGFyZSIsImVuYWJsZUNvbnRlbnRPZmZlclZlcnRpY2FsIiwiZW5hYmxlQ29tcGFyZUNvbnZlcnRDdXJyZW5jeSIsImVuYWJsZUNvbnNlbnRBbmRHVE0iLCJlbmFibGVGZWF0dXJlRW5nYWdlbWVudFN5c3RlbSIsImVuYWJsZUNydW1iUmVmcmVzaCIsImVuYWJsZUNTTiIsImVuYWJsZUN1cnJlbmN5Q29udmVydGVyIiwiZW5hYmxlRGFya01vZGUiLCJlbmFibGVEaWRvbWkiLCJlbmFibGVEb2NrQWRkVG9Gb2xsb3dpbmciLCJlbmFibGVEb2NrUG9ydGZvbGlvQ29udHJvbCIsImVuYWJsZURvY2tUb3BBZCIsImVuYWJsZUV4cGVyaW1lbnRhbERvY2tNb2R1bGVzIiwiZW5hYmxlRm9sbG93IiwiZW5hYmxlRWFybmluZ3NUcmFuc2NyaXB0IiwiZW5hYmxlRWFybmluZ3NUcmFuc2NyaXB0QUkiLCJlbmFibGVFbnRpdHlEaXNjb3ZlciIsImVuYWJsZUVudGl0eURpc2NvdmVySW5TdHJlYW0iLCJlbmFibGVIaXN0b3JpY2FsU3RvY2tQaWNrcyIsImVuYWJsZUhvbWVOZXdzU3RyZWFtTmV3c2xldHRlciIsImVuYWJsZUxhenlNaWRDZW50ZXIyTkFkcyIsImVuYWJsZUxhenlRU1AiLCJlbmFibGVTdHJlYW1pbmdOb3dCYXIiLCJlbmFibGVMb2NhbFNwb3RJTSIsImVuYWJsZU1hcmtldHNMZWFmSGVhdE1hcCIsImVuYWJsZU11bHRpUXVvdGUiLCJlbmFibGVNeU1vbmV5T3B0SW4iLCJlbmFibGVOZW9CYXNpY1BGcyIsImVuYWJsZU5lb0dyZWVuIiwiZW5hYmxlTmVvSG91c2VDYWxjUGFnZSIsImVuYWJsZU5lb0ludmVzdG1lbnRJZGVhIiwiZW5hYmxlTmVvTW9ydGdhZ2VDYWxjUGFnZSIsImVuYWJsZU5lb1FTUFJlcG9ydHNMZWFmIiwiZW5hYmxlTmVvUmVzZWFyY2hSZXBvcnQiLCJlbmFibGVOZXdIb21lTGF5b3V0IiwiZW5hYmxlTmltYnVzU3ViTmF2IiwiZW5hYmxlRW5oYW5jZWRTY3JlZW5lcnMiLCJlbmFibGVPcHRpbWl6ZWRTdHJlYW1EZXNpZ24iLCJlbmFibGVPdmVybmlnaHQiLCJlbmFibGVQZXJzb25hbEZpbmFuY2VOZXdzbGV0dGVySW50ZWdyYXRpb24iLCJlbmFibGVQZXJzb25hbEZpbmFuY2VaaWxsb3dJbnRlZ3JhdGlvbiIsImVuYWJsZVBmUHJlbWl1bSIsImVuYWJsZVBmU3RyZWFtaW5nIiwiZW5hYmxlUGluaG9sZVNjcmVlbnNob3RPR0ZvclF1b3RlIiwiZW5hYmxlUGx1cyIsImVuYWJsZVBvbGFyaXNTZWFtbGVzc1Njcm9sbEFydGljbGVSZWNvbW1lbmRhdGlvbnMiLCJlbmFibGVQb3J0YWxTdG9ja1N0b3J5IiwiZW5hYmxlUHJpdmF0ZUNvbXBhbnkiLCJlbmFibGVQcml2YXRlQ29tcGFueVN1cnZleSIsImVuYWJsZVFTUDFQTmV3cyIsImVuYWJsZVFTUEFpQW5hbHlzdFNoZWV0IiwiZW5hYmxlUVNQQWlBbmFseXN0U2hlZXRDaGF0TGF0ZXhTdXBwb3J0IiwiZW5hYmxlUVNQQWlBbmFseXN0U2hlZXRDaGF0V2l0aFppcExhbWJkYSIsImVuYWJsZVFTUEFpQW5hbHlzdFNoZWV0T25ib2FyZGluZ1Rvb2x0aXAiLCJlbmFibGVRU1BDaGFydEVhcm5pbmdzIiwiZW5hYmxlUVNQQ2hhcnROZXdTaGFkaW5nIiwiZW5hYmxlUVNQQ2hhcnRSYW5nZVRvb2x0aXBzIiwiZW5hYmxlUVNQQ3J5cHRvTG9nbyIsImVuYWJsZVFTUER5bmFtaWNMYXlvdXQyIiwiZW5hYmxlUVNQRWFybmluZ3NWc1JldiIsImVuYWJsZVFTUEV4cGFuZGVkRWFybmluZ3MiLCJlbmFibGVRU1BDaGFydHNGaXNjYWxZZWFyIiwiZW5hYmxlUVNQSGlzdG9yeVBsdXNEb3dubG9hZCIsImVuYWJsZVFTUExpdmVFYXJuaW5ncyIsImVuYWJsZVFTUExpdmVFYXJuaW5nc0ZlYXR1cmVDdWUiLCJlbmFibGVRU1BIb2xkaW5nc0NhcmQiLCJlbmFibGVRU1BOYXZJY29uIiwiZW5hYmxlUVNQUXVvdGVIZWFkZXJWMiIsImVuYWJsZVFTUEhlYWRlclJlZGVzaWduIiwiZW5hYmxlUVNQQUlOZXdzSGVhZGxpbmVzIiwiZW5hYmxlUVNQU3RvY2tQaWNrcyIsImVuYWJsZVFTUFN0b2NrUGlja3NNRiIsImVuYWJsZVF1b3RlTG9va3VwIiwiZW5hYmxlUmVjZW50UXVvdGVzIiwiZW5hYmxlUmVzZWFyY2hIdWIiLCJlbmFibGVTY3JlZW5lckN1c3RvbUNvbHVtbnMiLCJlbmFibGVTY3JlZW5lckhlYXRNYXAiLCJlbmFibGVTY3JlZW5lcnNDb2xsYXBzZURvY2siLCJlbmFibGVTY3JlZW5lcnNDdXN0b21pc2VSZXN1bHRzIiwiZW5hYmxlU2NyZWVuZXJzU3BFYXJuaW5ncyIsImVuYWJsZVNjcmVlbmVyc0Rvd25sb2FkIiwiZW5hYmxlU2NyZWVuZXJzSW5kZXgiLCJlbmFibGVTY3JlZW5lcnNFeGNoYW5nZSIsImVuYWJsZVNFQ0ZpbGluZyIsImVuYWJsZVNraXBOYXYiLCJlbmFibGVTa2lwVG9Eb2NrIiwiZW5hYmxlU2tpcFRvTmF2IiwiZW5hYmxlU21hcnRBc3NldE1zZ0EiLCJlbmFibGVTdG9ja1BpY2tzVGFibGVTb3J0IiwiZW5hYmxlU3RvY2tQaWNrc1RhYmxlRmlsdGVyaW5nIiwiZW5hYmxlU3RvY2tTdG9yeVBmUGFnZSIsImVuYWJsZVRpY2tlckFJSW5zaWdodHMiLCJlbmFibGVUcmFkZU5vdyIsImVuYWJsZVVwZ3JhZGVCYWRnZURlc2lnbiIsImVuYWJsZVVuaWZpZWRDb250ZW50U3RyZWFtIiwiZW5hYmxlVmlkZW9Jbkhlcm8iLCJlbmFibGVEb2NrUXVvdGVFdmVudHNNb2R1bGUiLCJlbmFibGVQZkRldGFpbERvY2tDb2xsYXBzZSIsImVuYWJsZVBmUHJpdmF0ZUNvbXBhbnkiLCJlbmFibGVIb25leUxpbmtzIiwicGFydG5lckFBUlAiLCJlbmFibGVGb2xsb3dlZExhdGVzdE5ld3MiLCJlbmFibGVDR0ZvbGxvd2VkTGF0ZXN0TmV3cyIsImVuYWJsZVN0b2NrUGlja3MiLCJlbmFibGVTdG9ja1BpY2tzQ2FyZEhvbWUiLCJlbmFibGVTdG9ja1BpY2tzUHJvZHVjdGlvbiIsImVuYWJsZURvY2tNb2R1bGVEZXNjcmlwdGlvbnMiLCJlbmFibGVTaW1wbGVIZWFkZXJDaGVja291dCIsImVuYWJsZURvY2tGb290ZXJTZXR0aW5ncyIsImVuYWJsZU1vc3RQb3B1bGFyQ0NhcmRzIiwiZW5hYmxlQ3JlZGl0Q2FyZENvbXBhcmUiLCJlbmFibGVDcmVkaXRDYXJkQ29tcG9zaXRlSWQiLCJlbmFibGVHb29nbGVBbmFseXRpY3MiLCJkaXNhYmxlTWFya2V0UHN5Y2hGb3JTdG9ja01hcmtldE5ld3MiLCJlbmFibGVUcmFuc3BhcmVudENoYXJ0IiwiZGlzYWJsZVN1c3RhaW5hYmlsaXR5IiwiZW5hYmxlVHJhbnNVbmlvbkxhbmRpbmdQYWdlIiwiY29uZGl0b25hbGx5RGlzYWJsZVRvcGljRm9sbG93IiwicHJlV29ya3NwYWNlU3Vic0h1YiIsImVuYWJsZUNvbW11bml0eVR4blRva2VuIiwiZW5hYmxlTmV3VmlkZW9MaXZlUGxhY2VtZW50IiwiZW5hYmxlTmV3c0h1Yk1vZHVsYXJDb250ZW50IiwiZW5hYmxlVG9waWNNb2R1bGFyQ29udGVudCIsImVuYWJsZUNyZWRpdENhcmRDb21wYXJlUEZBcnRpY2xlIiwiZW5hYmxlTW9ydGdhZ2VDYWxjdWxhdG9yRGlyZWN0TGluayIsImVuYWJsZUNvbW11bml0eUlubGluZVNlZU1vcmVDb21tZW50cyIsImVuYWJsZUNvbXBhcmVGZWF0dXJlcyIsImVuYWJsZUdlbmVyaWNIZWF0TWFwIiwiZW5hYmxlUVNQSW5kdXN0cnlIZWF0bWFwIiwiZW5hYmxlTWFuYWdlQWNjb3VudHMiLCJlbmFibGVNeU1vbmV5IiwiZW5hYmxlTXlNb25leUNyZWRpdEhpc3RvcnkiLCJlbmFibGVNeU1vbmV5U3luY0FjY291bnRzUG9sbGluZyIsImVuYWJsZVlQRkNyZWRpdEZhY3RvckRldGFpbHMiXSwiaXNEZWJ1ZyI6ZmFsc2UsImlzRm9yU2NyZWVuc2hvdCI6ZmFsc2UsImlzV2VidmlldyI6ZmFsc2UsInRoZW1lIjoiYXV0byIsInBucklEIjoiIiwiaXNFcnJvciI6ZmFsc2UsImd1Y0p1cmlzZGljdGlvbiI6IlVBIiwiYXJlQWRzRW5hYmxlZCI6dHJ1ZSwiY2NwYSI6eyJ3YXJuaW5nIjoiIiwiZm9vdGVyU2VxdWVuY2UiOlsidGVybXNfYW5kX3ByaXZhY3kiLCJkYXNoYm9hcmQiXSwibGlua3MiOnsiZGFzaGJvYXJkIjp7InVybCI6Imh0dHBzOi8vZ3VjZS55YWhvby5jb20vcHJpdmFjeS1kYXNoYm9hcmQ/bG9jYWxlPWVuLVVTIiwibGFiZWwiOiJQcml2YWN5IERhc2hib2FyZCIsImlkIjoicHJpdmFjeS1saW5rLWRhc2hib2FyZCJ9LCJ0ZXJtc19hbmRfcHJpdmFjeSI6eyJtdWx0aXVybCI6dHJ1ZSwibGFiZWwiOiIke3Rlcm1zX2xpbmt9VGVybXMke2VuZF9saW5rfSBhbmQgJHtwcml2YWN5X2xpbmt9UHJpdmFjeSBQb2xpY3kke2VuZF9saW5rfSIsInVybHMiOnsidGVybXNfbGluayI6Imh0dHBzOi8vZ3VjZS55YWhvby5jb20vdGVybXM/bG9jYWxlPWVuLVVTIiwicHJpdmFjeV9saW5rIjoiaHR0cHM6Ly9ndWNlLnlhaG9vLmNvbS9wcml2YWN5LXBvbGljeT9sb2NhbGU9ZW4tVVMifSwiaWRzIjp7InRlcm1zX2xpbmsiOiJwcml2YWN5LWxpbmstdGVybXMtbGluayIsInByaXZhY3lfbGluayI6InByaXZhY3ktbGluay1wcml2YWN5LWxpbmsifX19fSwieXJpZCI6IjZ0MGR2MmxrbjFpbjAiLCJ1c2VyIjp7ImFnZSI6LTIxNDc0ODM2NDgsImNydW1iIjoiOHkxZ1I5UFgzdEQiLCJmaXJzdE5hbWUiOm51bGwsImdlbmRlciI6IiIsInllYXIiOjB9LCJzZWFyY2hDcnVtYiI6IjYvWW1jYmdGYXFTIn19
                                    '''
                                    self.page.run_cdp("Fetch.continueRequest", requestId=requestId, url=url,
                                                      method="POST", postData=postData,
                                                      interceptResponse=True)  # todo:允许响应体被拦截
                                    target_requestIds.append(requestId)
                                else:
                                    logger.warning(f"监听到响应体,url:{url}")

                                    return_obj = self.page.run_cdp("Fetch.getResponseBody", requestId=requestId)
                                    # todo:只是监听响应体数据，立即放行，不做处理
                                    self.page.run_cdp("Fetch.continueRequest",
                                                      requestId=requestId)  # todo:较小概率会失败，不知道Fetch.getResponseBody是否正常执行
                                    # todo:根据url和响应体处理
                                    # todo:https://finance.yahoo.com/xhr/ncp?location=US&queryRef=latestNews&serviceKey=ncp_fin&listName=WPS.MU-latest-news&lang=en-US&region=US
                                    # todo:listName
                                    # todo:抽取task_mode和company_name
                                    parsed_url = urlparse(url)
                                    query_params = parse_qs(parsed_url.query)
                                    list_name = query_params.get('listName', [''])[0]
                                    symbol, page_mode = list_name.split('-', 1)
                                    unique_id = f"{symbol.lower()}_{page_mode.lower()}"
                                    json_file_path = os.path.join(current_task_fold, f"{unique_id}.json")
                                    # todo:logger.success(return_obj)
                                    body = return_obj['body']
                                    is_base64 = return_obj.get('base64Encoded', False)
                                    if is_base64:
                                        # print("🔓 检测到 Base64 编码，正在解码...")
                                        # Base64 解码
                                        decoded_body = base64.b64decode(body)
                                        # print(f"解码后长度: {len(decoded_body)}")
                                        text_content = decoded_body.decode('utf-8')
                                        json_data = json.loads(text_content)
                                        # todo:remainingCount
                                        remainingCount = json_data.get("data", {}).get("tickerStream", {}).get(
                                            "pagination", {}).get("remainingCount")
                                        if remainingCount == 0:
                                            # todo:数据保存完毕，可以停止翻页了
                                            self.scrolling_stop_flag = True
                                        else:
                                            self.scrolling_stop_flag = False
                                        html_content = json.dumps(json_data)
                                    else:
                                        print("📄 普通文本响应")
                                        print(f"响应内容: {body[:200]}...")
                                        html_content = body
                                    with open(json_file_path, "w", encoding="utf-8") as f:
                                        f.write(html_content)
                                    # #todo:数据保存完毕，可以停止翻页了
                                    # self.scrolling_stop_flag=True
                                    logger.success(f"symbol:{symbol},page_mode:{page_mode} saved!")

                            self.page.driver.set_callback("Fetch.requestPaused", handle_requestPaused)
                            self.page.run_cdp("Fetch.enable", patterns=patterns)
                            unique_id = f"{symbol.lower()}_{page_mode.lower()}"
                            json_file_path = os.path.join(current_task_fold, f"{unique_id}.json")
                            if not os.path.exists(json_file_path):
                                self.scrolling_stop_flag = False
                                self.page.get(url=page_url)
                                start_time = int(time.time())
                                # todo:往下翻滚页面 |设置最长等待时长
                                while True:
                                    current_page_url = self.page.url
                                    if "err=404" in current_page_url:
                                        # todo:https://finance.yahoo.com/?err=404
                                        logger.warning(current_page_url)
                                        self.page.get(url=page_url)
                                        start_time = int(time.time())
                                    # todo:https://query1.finance.yahoo.com/ws/market-analytics/v1/finance/nonsubscriber/researchreport?symbol=SSL&amp;reportId=0001205613-25-000064_314590&amp;getSecReport=true&amp;lang=en-US&amp;region=US
                                    # todo:翻页
                                    self.page.run_cdp("Runtime.evaluate",
                                                      expression="window.scrollTo(0, document.body.scrollHeight);")
                                    time_gap = int(time.time() - start_time)
                                    if time_gap >= max_scrolling_time:
                                        break
                                    if self.scrolling_stop_flag:
                                        break
                                # logger.warning("暂停:")
                            else:
                                logger.success("Already exists")
                            # todo:读取json数据，解析数据
                            if os.path.exists(json_file_path):
                                with open(json_file_path, "r", encoding="utf-8") as f:
                                    html_content = f.read()
                                data_list = parse_news_list_json(html_content, page_mode)
                                for data_dict in data_list:
                                    # todo:删除一些字段
                                    data_dict.update(row_dict)
                                    total_data_list.append(data_dict)
                                    # logger.success(total_data_list)
                        else:
                            logger.warning("数据量不足20条，无需翻页")
        pd.DataFrame(deepcopy(total_data_list)).to_excel(os.path.join(self.data_root, "news_list_total.xlsx"),
                                                         index=False)

    def handle_task_four(self):
        def check_page_valid(html_content):
            if not "body" in html_content:
                return False
            if "services will no longer be accessible from mainland China" in html_content:
                return False
            return True

        def parse_news_details(html_content, page_mode):
            def check_page_valid(html_content):
                if not html_content:
                    return False
                return True
                if not "body" in html_content:
                    return False
                return True

            def improved_get_text(element):
                """改进的 get_text 方法"""
                if not element:
                    return ""
                # 临时替换 br 标签为换行符标记
                for br in element.find_all('br'):
                    br.replace_with('\n')
                # 获取所有文本，包括特殊字符
                text = element.get_text()
                # 解码 HTML 实体
                text = html.unescape(text)
                # 智能清理空白
                lines = text.split('\n')
                cleaned_lines = []
                for line in lines:
                    line = line.strip()
                    if line:
                        cleaned_lines.append(line)
                # 重新组合，保持合理的换行
                result = '\n'.join(cleaned_lines)
                return result

            def find_target_script(tag):
                if tag.name == 'script' and tag.has_attr('data-url'):
                    data_url = tag['data-url']
                    return data_url.startswith(
                        'https://query1.finance.yahoo.com/ws/market-analytics/v1/finance/nonsubscriber/researchreport')
                return False

            if "A Silver or Gold subscription plan is required to access" in html_content:
                return []
            '''
            https://finance.yahoo.com/news/lupin-ltd-bom-500257-q2-070045187.html
            2026-01-23 17:48:24.197 | DEBUG    | __main__:handle_task_four:1275 - D:\workspace\com.yahoo.finance\data\news_details\html\baa626b493b02ad7adec1f80eb5aa57ead21f9278403b6d408c5f94119de4458.html
            '''
            soup = bs4(html_content, "html.parser")
            # todo:['latest-news','earnings-calls','press-releases','sec-filing']
            data_list = list()
            if page_mode in ['latest-news', 'press-releases']:
                data_dict = dict()
                article_title = ""
                h1_tag = soup.find(name="h1", class_="cover-title")
                if h1_tag:
                    article_title = h1_tag.get_text().strip()
                author = ""
                div_tag = soup.find(name="div", class_="byline-attr-author")
                if div_tag:
                    author = div_tag.get_text().strip()
                published_time = ""
                div_tag = soup.find(name="div", class_="byline-attr-time-style")
                if div_tag:
                    time_tag = soup.find(name="time")
                    if time_tag:
                        published_time = time_tag.get_text().strip()
                article_content = ""
                div_tag = soup.find(name="div", class_="body-wrap")
                if div_tag:
                    article_content = improved_get_text(div_tag)
                data_dict["article_title"] = article_title
                data_dict['author'] = author
                data_dict['published_time'] = published_time
                data_dict['article_content'] = article_content
                if data_dict:
                    data_list.append(deepcopy(data_dict))
            if page_mode in ['earnings-calls']:
                data_dict = dict()
                article_title = author = article_content = published_time = ""
                h1_tag = soup.find(name="h1", attrs={"data-testid": "typography"})
                if h1_tag:
                    article_title = h1_tag.get_text().strip()
                div_tag = soup.find(name="div", class_="author")
                if div_tag:
                    a_tag = div_tag.find('a')
                    if a_tag:
                        span_tag = a_tag.find("span")
                        if span_tag:
                            author = span_tag.get_text().strip()
                        span_tag = div_tag.find("span", class_="type-label-md-reg")
                        if span_tag:
                            published_time = span_tag.get_text().strip()
                article_content_parts = list()
                div_tag = soup.find(name="div", attrs={"slot": "lead"})
                if div_tag:
                    content_part = improved_get_text(div_tag)
                    article_content_parts.append(content_part)
                div_tag = soup.find(name="div", class_="items")
                if div_tag:
                    content_part = improved_get_text(div_tag)
                    article_content_parts.append(content_part)
                article_content = "\n".join(article_content_parts)
                data_dict["article_title"] = article_title
                data_dict['author'] = author
                data_dict['published_time'] = published_time
                data_dict['article_content'] = article_content
                if data_dict:
                    data_list.append(deepcopy(data_dict))

            if page_mode in ['sec-filing']:
                '''
                <script type="application/json" data-sveltekit-fetched data-url="https://query1.finance.yahoo.com/ws/market-analytics/v1/finance/nonsubscriber/researchreport?symbol=CPIX&amp;reportId=0001087294-25-000023_1087294&amp;getSecReport=true&amp;lang=en-US&amp;region=US" data-ttl="3600">{"status":200,"statusText":"OK","headers":{},"body":"{\"finance\":{\"result\":{\"id\":\"0001087294-25-000023_1087294\",\"type\":\"Corporate Changes & Voting Matters\",\"title\":\"CPIX : 8-K Current report filing\",\"description\":\"Current report filing\",\"filingDate\":1763942400000,\"snapshotUrl\":\"https://cdn.yahoofinance.com/prod/sec-reports-thumbnails/0001087294/000108729425000023/thumbnail.png\",\"formType\":\"8-K\",\"relatedSECReports\":[{\"id\":\"0001087294-25-000020_1087294\",\"title\":\"10-Q Quarterly report pursuant to Section 13 or 15(d)\",\"filingDate\":1762473600000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001087294-25-000017_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1762214400000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001087294-25-000012_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1761004800000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-039326_1087294\",\"title\":\"10-Q Quarterly report pursuant to Section 13 or 15(d)\",\"filingDate\":1754611200000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-037923_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1754352000000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-024342_1087294\",\"title\":\"10-Q Quarterly report pursuant to Section 13 or 15(d)\",\"filingDate\":1746748800000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-022753_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1746489600000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-020222_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1745798400000,\"symbols\":[\"CPIX\"]},{\"id\":\"0001628280-25-013875_1087294\",\"title\":\"8-K Current report filing\",\"filingDate\":1742342400000,\"symbols\":[\"CPIX\"]}],\"exhibits\":[{\"type\":\"8-K\",\"url\":\"https://cdn.yahoofinance.com/prod/sec-filings/0001087294/000108729425000023/cpix-20251118.htm\"},{\"type\":\"EX-10.1\",\"url\":\"https://cdn.yahoofinance.com/prod/sec-filings/0001087294/000108729425000023/cumberlandpharm-1stamdtoar.htm\"}],\"symbols\":[\"CPIX\"]},\"error\":null}}"}</script>
                '''
                data_dict = dict()
                # todo:没有作者
                article_title = author = article_content = published_time = ""
                # todo:data-testid="sec-filing-header"
                section_tag = soup.find(name="section", attrs={"data-testid": "sec-filing-header"})
                if section_tag:
                    # todo:data-testid="typography"
                    h2_tag = section_tag.find(name="h2", attrs={"data-testid": "typography"})
                    if h2_tag:
                        article_title = h2_tag.get_text().strip()
                    span_tags = section_tag.find_all(name="span")
                    if span_tags:
                        last_span_tag = span_tags[-1]
                        published_time = last_span_tag.get_text().strip()
                target_script = soup.find(find_target_script)
                if target_script:
                    json_text = target_script.text.strip()
                    json_data = json.loads(json_text)
                    body = json_data.get("body")
                    json_body = []
                    if body:
                        json_body = json.loads(body)
                    '''
                    {'finance': {'result': {'id': '0001087294-25-000023_1087294', 'type': 'Corporate Changes & Voting Matters', 'title': 'CPIX : 8-K Current report filing', 'description': 'Current report filing', 'filingDate': 1763942400000, 'snapshotUrl': 'https://cdn.yahoofinance.com/prod/sec-reports-thumbnails/0001087294/000108729425000023/thumbnail.png', 'formType': '8-K', 'relatedSECReports': [{'id': '0001087294-25-000020_1087294', 'title': '10-Q Quarterly report pursuant to Section 13 or 15(d)', 'filingDate': 1762473600000, 'symbols': ['CPIX']}, {'id': '0001087294-25-000017_1087294', 'title': '8-K Current report filing', 'filingDate': 1762214400000, 'symbols': ['CPIX']}, {'id': '0001087294-25-000012_1087294', 'title': '8-K Current report filing', 'filingDate': 1761004800000, 'symbols': ['CPIX']}, {'id': '0001628280-25-039326_1087294', 'title': '10-Q Quarterly report pursuant to Section 13 or 15(d)', 'filingDate': 1754611200000, 'symbols': ['CPIX']}, {'id': '0001628280-25-037923_1087294', 'title': '8-K Current report filing', 'filingDate': 1754352000000, 'symbols': ['CPIX']}, {'id': '0001628280-25-024342_1087294', 'title': '10-Q Quarterly report pursuant to Section 13 or 15(d)', 'filingDate': 1746748800000, 'symbols': ['CPIX']}, {'id': '0001628280-25-022753_1087294', 'title': '8-K Current report filing', 'filingDate': 1746489600000, 'symbols': ['CPIX']}, {'id': '0001628280-25-020222_1087294', 'title': '8-K Current report filing', 'filingDate': 1745798400000, 'symbols': ['CPIX']}, {'id': '0001628280-25-013875_1087294', 'title': '8-K Current report filing', 'filingDate': 1742342400000, 'symbols': ['CPIX']}], 'exhibits': [{'type': '8-K', 'url': 'https://cdn.yahoofinance.com/prod/sec-filings/0001087294/000108729425000023/cpix-20251118.htm'}, {'type': 'EX-10.1', 'url': 'https://cdn.yahoofinance.com/prod/sec-filings/0001087294/000108729425000023/cumberlandpharm-1stamdtoar.htm'}], 'symbols': ['CPIX']}, 'error': None}}
                    '''
                    exhibits = json_body.get("finance", {}).get("result", {}).get("exhibits", [])
                    article_content_list = list()

                    for exhibit_dict in exhibits:
                        url = exhibit_dict.get("url")
                        if url:
                            article_content_dict = dict()
                            article_content_dict['content_url'] = url
                            logger.debug(url)
                            # todo:特例
                            if not (url.endswith(".htm") or url.endswith(".html")):
                                continue
                            current_task_fold = os.path.join(self.data_root, "pdf", "html")
                            if not os.path.exists(current_task_fold):
                                os.makedirs(current_task_fold)
                            unique_id = hashlib.sha256(url.encode('utf-8')).hexdigest()
                            html_file_path = os.path.join(current_task_fold, f"{unique_id}.htm")
                            if not os.path.exists(html_file_path):
                                for i in range(3):
                                    self.fetch_flag = False
                                    if self.fetch_flag:
                                        html_content = self.fetch_html_data(html_url=url)
                                    else:
                                        html_content = self.get_base_page(url=url)
                                    if check_page_valid(html_content):
                                        self.block_times = 0
                                        with open(html_file_path, "w", encoding='utf-8') as f:
                                            f.write(html_content)
                                        break
                                    else:
                                        logger.debug("try again")
                                        logger.debug(url)
                                        # logger.error(html_content)
                                        self.block_times += 1
                                if self.block_times >= 3:
                                    if not self.fetch_flag:
                                        self.update_cookie_local()
                                    html_content = ""
                                if self.block_times >= 10:
                                    logger.error("help me")
                                    continue
                                    input()
                            else:
                                with open(html_file_path, "r", encoding='utf-8') as f:
                                    html_content = f.read()
                            self.fetch_flag = True
                            article_content_dict['content_raw'] = html_content
                            # todo:暂不传入，以免影响mysql性能
                            article_content_dict['content_raw'] = ""
                            soup = bs4(html_content, 'html.parser')
                            body_tag = soup.find('body')
                            content_text = improved_get_text(body_tag)
                            article_content_dict['content_text'] = content_text
                            article_content_list.append(deepcopy(article_content_dict))
                    if article_content_list:
                        article_content = json.dumps(article_content_list)
                data_dict["article_title"] = article_title
                data_dict['author'] = author
                data_dict['published_time'] = published_time
                data_dict['article_content'] = article_content
                if data_dict:
                    data_list.append(deepcopy(data_dict))
            return deepcopy(data_list)

        def save_task_four_data(dict_list):
            '''
            CREATE TABLE ods_fic_yahoo_finance_news_article_test_2(
                        id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                        company_name TEXT COMMENT '公司名称',
                        stock_code VARCHAR(100) COMMENT '股票代码',
                        exchange TEXT COMMENT '交易所',
                        source TEXT COMMENT '来源',
                        industry TEXT COMMENT '行业',
                        page_mode TEXT COMMENT '页面标签',
                        article_title TEXT COMMENT '标题',
                        published_time TEXT COMMENT '发布日期',
                        author TEXT COMMENT '作者',
                        article_content LONGTEXT COMMENT '正文',
                        content_url VARCHAR(2048) NOT NULL COMMENT '页面URL',
                        content_raw MEDIUMTEXT NOT NULL COMMENT '存储原始页面内容',
                        content_hash CHAR(64) COMMENT '内容的SHA256哈希',
                        content_created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '采集时间'
             ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

              "公司页：公司名称，股票代码，官网地址，来源(取网址www后的第一个单词，举例该来源为morningstar)
              news页：标题、发布日期、作者、正文"

              ALTER TABLE ods_fic_yahoo_finance_news_article_test_2
              ADD UNIQUE INDEX only_index (`stock_code`(150), `content_hash`);
            '''

            if not dict_list:
                return False
            first_data_list = []
            for data_dict in dict_list:
                first_data_dict = deepcopy(data_dict)
                first_data_list.append(deepcopy(first_data_dict))
                self.save_data_to_sql(table_name="ods_fic_yahoo_finance_news_article_test",
                                      dict_list=deepcopy(first_data_list))

        # todo:lastest-news 和 press-releases
        # todo:https://finance.yahoo.com/xhr/news
        uuid = "40a8b58d-d35f-35be-a083-fe69c9d93a7e"
        params = {
            "appid": "finance_web",
            "features": "allowSendingDomainPathToNCP,disableTranscripts,enableXrayNcp,finRedesignMorpheus,filter3pAtoms,filterNonGdprEmbeds,noRapidClickClass",
            "site": "finance",
            "lang": "en-US",
            "region": "US",
            "uuid": uuid
        }

        source_excel_file = os.path.join(self.data_root, "news_list_total.xlsx")
        df = pd.read_excel(source_excel_file)
        current_task_fold = os.path.join(self.data_root, "news_details", "html")
        if not os.path.exists(current_task_fold):
            os.makedirs(current_task_fold)

        # todo:填充Nan值
        df = df.fillna('')
        # todo:随机一下，多线程
        # df = df.sample(frac=1).reset_index(drop=True)
        # todo:设置随机种子
        # shuffled_df = df.sample(frac=1, random_state=42).reset_index(drop=True)
        for index, row in df.iterrows():
            # todo:必不可少
            row_dict = row.to_dict()
            detail_link = row_dict.get("detail_link")
            if detail_link.count(self.root_website) == 2:
                # todo:https://finance.yahoo.comhttps://finance.yahoo.com/news/lupin-avas-launch-namuscla-italy-090000307.html
                detail_link = detail_link.replace(self.root_website, "", 1)
            if not self.root_website in detail_link:
                # todo:非正规链接，不采集，不予理会
                # todo:https://www.barrons.com/livecoverage/stock-market-news-today-112625/card/enterprise-software-health-care-stocks-miss-out-on-broader-rally-ROPVDUhN8V1A92cTUhtH?siteid=yhoof2&yptr=yahoo
                continue
            page_mode = row_dict.get("page_mode")
            unique_id = hashlib.sha256(detail_link.encode('utf-8')).hexdigest()
            html_file_path = os.path.join(current_task_fold, f"{unique_id}.html")
            if not os.path.exists(html_file_path):
                logger.debug(detail_link)
                logger.debug(html_file_path)
                for i in range(3):
                    if self.fetch_flag:
                        html_content = self.fetch_html_data(html_url=detail_link)
                    else:
                        html_content = self.get_base_page(url=detail_link)
                    if check_page_valid(html_content):
                        self.block_times = 0
                        with open(html_file_path, "w", encoding='utf-8') as f:
                            f.write(html_content)
                        break
                    else:
                        logger.debug("try again")
                        logger.error(html_content)  # todo:Edge: Too Many Requests
                        logger.error(len(html_content))
                        self.block_times += 1
                if self.block_times >= 3:
                    if not self.fetch_flag:
                        self.update_cookie_local()
                    continue
                if self.block_times >= 10:
                    logger.error("help me")
                    input()
            else:
                logger.success("already input")
                continue
                with open(html_file_path, "r", encoding='utf-8') as f:
                    html_content = f.read()
            data_list = parse_news_details(html_content, page_mode)
            for data_dict in data_list:
                company_name = row_dict.get("longname", "")  # todo:还有shortname,差不多
                if not company_name or isinstance(company_name, float):
                    company_name = row_dict.get("shortname", "")
                if not company_name or isinstance(company_name, float):
                    continue
                symbol = row_dict.get("symbol", "")
                industry = row_dict.get("industry", "")
                if not industry or isinstance(industry, float):
                    industry = ""
                exchange = row_dict.get("exchange", "")  # todo:交易所
                more_data_dict = {
                    "company_name": company_name,
                    "stock_code": symbol,
                    "exchange": exchange,
                    "industry": industry,
                    "page_mode": page_mode,
                    "source": "yahoo.finance",
                    "content_url": detail_link,
                    "content_raw": html_content,
                    "content_hash": hashlib.sha256(html_content.encode('utf-8')).hexdigest()
                }
                data_dict.update(more_data_dict)
                save_task_four_data(deepcopy([data_dict]))

    def handle_tasks(self):
        # todo:定期更新，不建议日更
        # todo:检索有股票代码的公司      |https://query2.finance.yahoo.com/v1/finance/search
        self.handle_task_one()

        input()

        # todo:定期更新，不建议日更
        # todo:获取公司官网等基本信息    |https://www.morningstar.com/api/v2/stocks/xbom/500257/quote
        # self.handle_task_two()

        # todo:这个相当于全量采集+日更增量 |重新请求news列表
        # todo:获取news列表            |https://www.morningstar.com/api/v2/stocks/xbom/500257/news
        # self.handle_task_three()

        # todo:这个相当于全量采集+日更增量 |历史数据不删除
        # todo:获取news详情            |https://www.morningstar.com/api/v2/news/dow-jones/202601126159/nvidia-eli-lilly-to-launch-ai-powered-co-innovation-lab-update
        self.handle_task_four()

        # todo:https://finance.yahoo.comhttps://finance.yahoo.com/news/lupin-avas-launch-namuscla-italy-090000307.html

        # todo:存储数据库

    def save_data_to_sql(self, table_name, dict_list):
        if not dict_list:
            return False
        value_list = []
        for dict_data in dict_list:
            value_list.append(tuple(dict_data.values()))
        fields = list(dict_list[0].keys())
        placeholders = ", ".join(["%s"] * len(fields))  # 占位符：%s, %s, ...
        insert_many_sql = f"""
                        INSERT IGNORE INTO fic_ods.{table_name} ({", ".join(fields)})
                        VALUES ({placeholders})
                    """

        update_clause = ", ".join([f"{f}=VALUES({f})" for f in fields])  # 更新所有字段

        insert_update_many_sql = f"""
                    INSERT INTO fic_ods.{table_name} ({", ".join(fields)})
                    VALUES ({placeholders})
                    ON DUPLICATE KEY UPDATE {update_clause}
                """

        for i in range(3):
            try:
                conn.ping(reconnect=True)
                cursor.executemany(insert_update_many_sql, value_list)
                conn.commit()
                logger.success("mysql执行成功!")
                break
            except Exception as error:
                logger.error(error)
                logger.error("*" * 100)
                # logger.error(value_list)
                logger.warning(insert_update_many_sql)
                input()
                return False
        return True

    def run(self):
        self.handle_tasks()


if __name__ == "__main__":
    spider = ClinicalTrialsArenaSpider()
    # spider.login()
    # input()
    spider.run()
    # spider.have_a_try()
