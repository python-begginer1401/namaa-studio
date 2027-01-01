from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (390,820,1440):
        page=browser.new_page(viewport={'width':width,'height':900})
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(Path('dist/index.html').resolve().as_uri())
        page.wait_for_selector('#chapters button')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.set_input_files('#file',{'name':'test.txt','mimeType':'text/plain','buffer':'السلام عليكم'.encode()})
        page.wait_for_function('document.getElementById("script").value.length>0')
        assert '2' in page.inner_text('#count')
        from io import BytesIO
        import zipfile
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            z.writestr('word/document.xml','<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t>نماء</w:t></w:p>')
        page.set_input_files('#file',{'name':'test.docx','mimeType':'application/octet-stream','buffer':buf.getvalue()})
        page.wait_for_function('document.getElementById("script").value==="نماء"')
        page.click('#chapters button:nth-child(3)')
        page.wait_for_selector('dialog[open]',timeout=12000)
        assert page.eval_on_selector('video','v=>v.paused')
        page.click('#answers button:nth-child(2)')
        assert '1 / 3' in page.inner_text('#score')
        page.click('#resume')
        page.click('#language')
        page.wait_for_selector('html[lang=en]')
        assert not errors,errors
        page.screenshot(path=f'layout-{width}.png',full_page=True)
        page.close()
    browser.close()
