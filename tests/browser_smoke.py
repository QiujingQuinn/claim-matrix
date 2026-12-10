"""Optional real-browser smoke, uses the installed Chromium without policy workarounds."""
import tempfile,threading,os,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from claim_matrix.ui import make_server

def main():
    with tempfile.TemporaryDirectory() as tmp,make_server(0,Path(tmp)/'workspace.sqlite3') as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
                page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}/',timeout=10000);page.wait_for_function("document.querySelector('#msg').textContent.includes('工作区已加载')")
                page.locator('#demo').click();page.wait_for_function("document.querySelector('#editor').textContent.includes('CL-01')");page.locator('#audit').click();page.wait_for_function("document.querySelector('#stats b')!==null");assert page.locator('#stats b').all_text_contents()==['4','3','1'];print('PASS demo/audit')
                page.locator('#reason').fill('Initial demo');page.locator('#commit').click();page.wait_for_function("document.querySelector('#rev').textContent.includes('已保存版本 1')");page.reload();page.wait_for_function("document.querySelector('#editor').textContent.includes('CL-01')");print('PASS reload persistence')
                page.locator('#editor button').filter(has_text='编辑').first.click();page.locator('#recordform label').filter(has_text='责任人').locator('input').fill('team');page.locator('#apply').click();page.locator('#reason').fill('Owner updated');page.locator('#commit').click();page.wait_for_function("document.querySelector('#rev').textContent.includes('已保存版本 2')");print('PASS form editing/commit')
                with page.expect_download() as d:page.locator('#xlsxout').click()
                path=d.value.path();assert path.read_bytes().startswith(b'PK');page.locator('#xlsxin').set_input_files(path);page.wait_for_function("document.querySelector('#rev').textContent.includes('未保存草稿')");print('PASS XLSX download/import')
                page.locator('#gate').click();page.wait_for_function("document.querySelector('#details').textContent.includes('qualifier_loss')");print('PASS missing actual fields')
                page.locator('#history').click();page.wait_for_function("document.querySelector('#historylist').textContent.includes('Owner updated')");print('PASS history')
                if len(sys.argv)>1:page.screenshot(path=sys.argv[1],full_page=True)
                assert not errors,errors;browser.close()
        finally:server.shutdown();thread.join()
if __name__=='__main__':main()
