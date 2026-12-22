"""Run the actual renderer locally with a fake IPC boundary and no model credentials."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url = (Path(__file__).resolve().parents[2] / "opendive-src/src/electron/renderer/bar.html").as_uri()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for locale in ["tr-TR", "en-US"]:
        page = browser.new_page(locale=locale, viewport={"width":320, "height":256})
        page.add_init_script("""window.answers=[]; window.copies=[]; window.ok=true;
        window.opendive={onEvent:f=>window.emit=f,resize(){},copyText:async text=>{copies.push(text);return {ok:window.ok}},info:async()=>null,
            history:async()=>[{role:'agent',text:'x'.repeat(400)}],
            confirmRespond:(id,value)=>answers.push([id,value])}""")
        page.goto(url)
        page.evaluate("emit({type:'focus-task'})")
        task = page.get_by_role("textbox")
        expect(task).to_be_focused()
        tr = locale=="tr-TR"
        copy = page.get_by_role("button", name="Sonucu kopyala" if tr else "Copy result")
        feedback = page.locator("#copyFeedback")
        page.keyboard.press("Control+Shift+c")
        expect(feedback).to_contain_text("sonuç yok" if tr else "No result",timeout=1000)
        assert page.evaluate("copies")==[]
        expect(task).to_be_focused()
        page.keyboard.press("Enter")
        expect(task).to_have_attribute("aria-invalid","true",timeout=1200)
        page.keyboard.type("Hello")
        expect(task).not_to_have_attribute("aria-invalid","true")
        for key in ["Escape","Enter"]:
            page.evaluate("emit({type:'confirm', id:7, question:'Allow action?'})")
            dialog = page.get_by_role("alertdialog",name="Allow action?")
            expect(dialog).to_be_visible()
            expect(dialog.get_by_role("button").first).to_be_focused()
            if key=="Enter":
                page.keyboard.press("Tab")
                expect(dialog.get_by_role("button").last).to_be_focused()
            page.keyboard.press(key)
            expect(dialog).to_be_hidden()
            expect(task).to_be_focused()
        assert page.evaluate("answers")==[[7,False],[7,True]]
        page.evaluate("emit({type:'session',running:true})")
        expect(page.locator("#stop")).to_be_visible()
        expect(page.locator("#start")).to_be_hidden()
        page.evaluate("emit({type:'session',running:false})")
        page.evaluate("emit({type:'result',ok:false,reason:'model error: tool arguments were not valid JSON',decision:'error',steps:0})")
        page.keyboard.press("F8")
        report = page.locator("#taskReport")
        expect(report).to_be_focused(timeout=1000)
        expect(report).to_contain_text("0")
        page.keyboard.press("Tab")
        expect(copy).to_be_focused()
        page.keyboard.press("Enter")
        assert page.evaluate("copies")==[report.inner_text()]
        assert "Hello" not in report.inner_text() and "JSON" not in report.inner_text()
        expect(feedback).to_contain_text("doğrulandı" if tr else "verified")
        page.keyboard.press("F6")
        expect(task).to_be_focused()
        page.evaluate("emit({type:'session',running:true})")
        page.evaluate("emit({type:'done',summary:'Example document'})")
        page.evaluate("emit({type:'result',ok:true,decision:'done',steps:2})")
        page.evaluate("emit({type:'session',running:false})")
        page.keyboard.press("F8")
        expect(report).to_contain_text("Example document")
        page.evaluate("window.ok=false")
        page.keyboard.press("Control+Shift+c")
        expect(feedback).to_contain_text("doğrulanamadı" if tr else "could not verify")
        expect(report).to_be_focused()
        page.evaluate("window.ok=true")
        copy.click()
        expect(feedback).to_contain_text("doğrulandı" if tr else "verified")
        assert page.evaluate("copies.at(-1)")==report.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for reason, turkish, english in [
            ('gateway request failed: "x" is required for this action', 'yatay konum', 'horizontal position'),
            ('"y" is required for this action', 'dikey konum', 'vertical position'),
            ('"from_x" is required for this action', 'sürükleme başlangıc', 'drag start'),
            ('"to_y" is required for this action', 'sürükleme bitiş', 'drag end'),
            ('"scroll" needs both x and y, or neither', 'kaydırma konum', 'scroll position'),
            ('model response missing action', 'işlem türü', 'action type'),
            ('"text" must be a non-empty string', 'işlem bilgileri', 'action details'),
            ('actor returned no usable computer_action tool call', 'uygulanabilir bir komut', 'usable command'),
        ]:
            page.evaluate("reason => emit({type:'result',ok:false,reason,decision:'error',steps:0})",reason)
            page.keyboard.press("F8")
            expect(report).to_be_focused()
            expect(report).to_contain_text(turkish if tr else english,timeout=600)
            expect(report).to_have_accessible_name(report.inner_text())
            page.keyboard.press("F6")
            expect(task).to_be_focused()
        print(locale, "passed")
    browser.close()
