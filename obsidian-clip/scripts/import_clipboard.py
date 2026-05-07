# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "Pillow",
#     "beautifulsoup4",
#     "markdownify",
#     "requests",
#     "google-genai",
# ]
# ///
import os
import datetime
import re
import sys
import io
import shutil
import subprocess
import json
import base64
from urllib.parse import urlparse
import mimetypes
import urllib.parse

try:
    from PIL import ImageGrab, Image
    from bs4 import BeautifulSoup
    import markdownify
    import requests
    from google import genai
except ImportError:
    print("Required packages not found. Please run this script using uv: uv run scripts/import_clipboard.py")
    sys.exit(1)

def get_clipboard_data():
    """
    Gets content from the clipboard, detecting whether it's a file, image, or text.
    Returns a tuple (type, content) where type is "FILE", "IMAGE", "TEXT", or None.
    """
    # 1. Check for files using native macOS JXA (JavaScript for Automation)
    # This avoids needing the massive PyObjC library just to read file paths.
    jxa_script = """
    ObjC.import('AppKit');
    var pb = $.NSPasteboard.generalPasteboard;
    var types = pb.types;
    if (types.containsObject($.NSPasteboardTypeFileURL) || types.containsObject($.NSFilenamesPboardType)) {
        var classes = $.NSArray.arrayWithObject($.NSURL);
        var options = $.NSDictionary.dictionaryWithObjectForKey($.NSNumber.numberWithBool(true), $.NSPasteboardURLReadingFileURLsOnlyKey);
        var urls = pb.readObjectsForClassesOptions(classes, options);
        var paths = [];
        if (urls) {
            for(var i=0; i<urls.count; i++) {
                paths.push(urls.objectAtIndex(i).path.js);
            }
        }
        paths.join('\\n');
    } else {
        "";
    }
    """
    try:
        file_paths_str = subprocess.check_output(['osascript', '-l', 'JavaScript', '-e', jxa_script]).decode('utf-8').strip()
        if file_paths_str:
            return "FILE", file_paths_str.split('\n')
    except Exception as e:
        pass

    # 2. Check for images using Pillow's native macOS grabber
    try:
        grabbed_img = ImageGrab.grabclipboard()
        if isinstance(grabbed_img, Image.Image):
            return "IMAGE", grabbed_img
    except Exception as e:
        print(f"Error grabbing image: {e}")

    # 3. Check for HTML (Rich text from web browsers)
    jxa_html = """
    ObjC.import('AppKit');
    var pb = $.NSPasteboard.generalPasteboard;
    var html = pb.stringForType("public.html");
    var url = pb.stringForType("public.url");
    var htmlStr = html ? html.js : null;
    
    // 微信内置浏览器等 App 复制时可能不提供 html，而是提供富文本(RTF)，在此进行强制转换
    if (!htmlStr) {
        var classes = $.NSArray.arrayWithObject($.NSAttributedString);
        var options = {}; // $.NSDictionary.alloc.init() fallback
        if (pb.canReadObjectForClassesOptions(classes, options)) {
            var attrStrings = pb.readObjectsForClassesOptions(classes, options);
            if (attrStrings && attrStrings.count > 0) {
                var attrStr = attrStrings.objectAtIndex(0);
                var dict = $.NSDictionary.dictionaryWithObjectForKey($.NSHTMLTextDocumentType, $.NSDocumentTypeDocumentAttribute);
                var htmlData = attrStr.dataFromRangeDocumentAttributesError($.NSMakeRange(0, attrStr.length), dict, null);
                if (htmlData) {
                    var nsHtml = $.NSString.alloc.initWithDataEncoding(htmlData, $.NSUTF8StringEncoding);
                    if (nsHtml) { htmlStr = nsHtml.js; }
                }
            }
        }
    }
    
    if (htmlStr) { JSON.stringify({ html: htmlStr, url: url ? url.js : null }); } else { ""; }
    """
    try:
        jxa_out = subprocess.check_output(['osascript', '-l', 'JavaScript', '-e', jxa_html]).decode('utf-8').strip()
        if jxa_out:
            data = json.loads(jxa_out)
            if data.get("html"):
                return "HTML", data
    except Exception:
        pass

    # 4. Check for pure text using built-in pbpaste
    try:
        grabbed_text = subprocess.check_output(['pbpaste']).decode('utf-8').strip()
        if grabbed_text:
            return "TEXT", grabbed_text
    except Exception as e:
        pass

    return None, None

def sanitize_filename(text):
    # Take first line, truncate, remove special characters
    first_line = text.strip().split('\n')[0]
    # Remove MD link and image syntax if present
    first_line = re.sub(r'!\[\[.*?\]\]', '', first_line)
    first_line = re.sub(r'\[\[(.*?)\]\]', r'\1', first_line)
    # Remove invalid filename characters, including '#' for tags and brackets
    name = re.sub(r'[\\/*?:"<>|#\[\]]', '', first_line).strip()
    return name[:50] or "Untitled"

def generate_metadata_with_ai(content, content_type):
    """调用 Gemini 模型为内容生成智能标题和标签"""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("  [i] GEMINI_API_KEY not found in environment, skipping AI naming.")
        return None
        
    try:
        client = genai.Client(api_key=api_key)
        
        prompt = """
        你是一个高效率的知识管理助手。请分析以下内容（可能是一段文字、代码或一张图片），并为它生成：
        1. 一个简短精炼的标题 (title)，不要包含标点符号，不超过15个字，用于作为文件名。
        2. 2到3个相关的标签 (tags)，不要带#号，使用简短的词语。
        3. 如果内容较长或是图片，请生成一段 100 字以内的概括性摘要或描述 (summary)。如果内容极短无需摘要，可返回空字符串。
        
        请严格输出 JSON 格式，如下所示：
        {"title": "生成的标题", "tags": ["标签1", "标签2"], "summary": "这里是摘要内容..."}
        """
        
        config = genai.types.GenerateContentConfig(
            response_mime_type="application/json"
        )
        
        if content_type == "IMAGE":
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[prompt, content],
                config=config
            )
        elif content_type in ["TEXT", "HTML"]:
            # 如果文本过长，截取前 5000 字符防止 Token 浪费，足够起标题了
            text_to_analyze = content[:5000] if len(content) > 5000 else content
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[prompt, text_to_analyze],
                config=config
            )
        else:
            return None
            
        return json.loads(response.text)
    except Exception as e:
        print(f"  [!] AI generation failed: {e}")
        return None

def get_note_metadata(content, content_type, fallback_text):
    """封装 AI 调用与备用逻辑，统一返回标题、标签列表和摘要"""
    title = sanitize_filename(fallback_text)
    tags = []
    summary = ""
    ai_data = generate_metadata_with_ai(content, content_type)
    if ai_data:
        if ai_data.get("title"):
            title = sanitize_filename(ai_data["title"])
        tags = [f"#{t.replace('#', '')}" for t in ai_data.get("tags", [])]
        if ai_data.get("summary"):
            summary = f"> **AI 摘要**：{ai_data['summary']}\n\n"
    return title, tags, summary

def download_and_save_image(img_url, attachments_dir, page_url=None):
    """统一处理各路图片下载与保存逻辑，返回本地文件名"""
    if page_url and not img_url.startswith(('http', 'data:', 'file:')):
        img_url = urllib.parse.urljoin(page_url, img_url)
    elif img_url.startswith('//'):
        img_url = 'https:' + img_url
        
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S%f')
    try:
        if img_url.startswith('data:image'):
            header, encoded = img_url.split(",", 1)
            ext = ".png"
            if "jpeg" in header or "jpg" in header: ext = ".jpg"
            elif "gif" in header: ext = ".gif"
            elif "svg" in header: ext = ".svg"
            img_data = base64.b64decode(encoded) if ';base64' in header else urllib.parse.unquote(encoded).encode('utf-8')
            
        elif img_url.startswith('file://'):
            local_path = urllib.parse.unquote(urllib.parse.urlparse(img_url).path)
            with open(local_path, 'rb') as f: img_data = f.read()
            ext = os.path.splitext(local_path)[1] or '.png'
            
        elif img_url.startswith('http'):
            domain = urllib.parse.urlparse(img_url).netloc
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8'
            }
            if "qpic.cn" not in domain and "weixin.qq.com" not in domain:
                headers['Referer'] = f"https://{domain}/"
            resp = requests.get(img_url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            ext = mimetypes.guess_extension(resp.headers.get('Content-Type', '').split(';')[0])
            if not ext: ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1]
            if not ext or ext.lower() not in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']: ext = '.png'
            img_data = resp.content
        else:
            return None

        filename = f"web_img_{timestamp}{ext}"
        with open(os.path.join(attachments_dir, filename), 'wb') as f:
            f.write(img_data)
        return filename
    except Exception:
        return None

def get_vault_root():
    """通过向上查找 .obsidian 目录来自动定位 Vault 根路径"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    while current_dir != os.path.dirname(current_dir):  # 一直向上直到根目录
        if os.path.isdir(os.path.join(current_dir, '.obsidian')):
            return current_dir
        current_dir = os.path.dirname(current_dir)
    # 如果没找到（基本不可能），默认回退到脚本所在目录往上 4 级
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))

def main():
    vault_dir = get_vault_root()

    # Define base directories
    inbox_dir = os.path.join(vault_dir, "Inbox")
    raw_dir = os.path.join(vault_dir, "raw")
    attachments_dir = os.path.join(inbox_dir, "attachments")

    # Ensure directories exist
    os.makedirs(inbox_dir, exist_ok=True)
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(attachments_dir, exist_ok=True)

    clipboard_type, content = get_clipboard_data()

    if not content:
        print("Clipboard is empty or content type is not supported.")
        return

    date_str = datetime.date.today().strftime('%Y-%m-%d')

    if clipboard_type == "FILE":
        print("Detected file(s) in clipboard. Archiving to 'raw/'.")
        for file_path in content:
            filename = os.path.basename(file_path)
            dest_path = os.path.join(raw_dir, filename)
            
            if os.path.exists(dest_path):
                name, ext = os.path.splitext(filename)
                dest_path = os.path.join(raw_dir, f"{name}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}{ext}")
            
            try:
                shutil.copy(file_path, dest_path)
                print(f"  -> Archived '{filename}' to '{dest_path}'")
            except Exception as e:
                print(f"Error copying file {filename}: {e}")
        return # 提前结束文件处理分支

    # ---------------- 统一的数据流：构建 Markdown 笔记所需的信息 ----------------
    note_title, note_body, note_source = "", "", ""
    note_tags = ["#type/inbox"]
    summary_text = ""

    if clipboard_type == "IMAGE":
        print("Detected image in clipboard. Creating new note in 'Inbox/'.")
        note_title, ai_tags, summary_text = get_note_metadata(content, "IMAGE", "Pasted_Image")
        note_tags.extend(["#media/image"] + ai_tags)
        note_source = "clipboard-image"
        
        image_filename = f"{note_title}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.png"
        image_path = os.path.join(attachments_dir, image_filename)
        try:
            content.save(image_path, "PNG")
            note_body = f"![[attachments/{image_filename}]]\n"
            print(f"  -> Image saved to '{image_path}'")
        except Exception as e:
            print(f"Error processing image: {e}")

    elif clipboard_type == "HTML":
        print("Detected rich text (HTML) in clipboard. Processing text and downloading images...")
        html_content = content["html"]
        page_url = content.get("url")
        
        html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        html_content = re.sub(r'<!--.*?-->', '', html_content, flags=re.DOTALL)
        soup = BeautifulSoup(html_content, 'html.parser')
        for element in soup(["script", "style", "meta", "noscript", "link"]):
            element.decompose()
        
        images_downloaded = 0
        for img_tag in soup.find_all(['img', 'source']):
            real_url = None
            if img_tag.name == 'source':
                if img_tag.parent and img_tag.parent.name == 'picture':
                    val = img_tag.get('srcset')
                    if val:
                        real_url = val.split(',')[0].strip().split(' ')[0]
            else:
                for attr in ['data-src', 'data-original-src', 'data-original', 'data-actualsrc', 'data-url', 'src', 'srcset']:
                    val = img_tag.get(attr)
                    if val:
                        val = val.strip()
                        if attr == 'srcset':
                            val = val.split(',')[0].strip().split(' ')[0]
                        if val.startswith('data:') and not val.startswith('data:image'):
                            continue
                        real_url = val
                        break
            
            if not real_url:
                continue
                
            filename = download_and_save_image(real_url, attachments_dir, page_url)
            if filename:
                target_tag = img_tag if img_tag.name == 'img' else img_tag.parent.find('img')
                if target_tag:
                    target_tag.attrs = {'src': f"OBS_IMG_PLACEHOLDER_{filename}"}
                images_downloaded += 1

        md_content = markdownify.markdownify(str(soup), heading_style="ATX", strip=['script', 'style']).strip()
        
        raw_url_pattern = re.compile(r'(?<!\]\()(?<!\w)(https?://[^\s<>"]+\.(?:png|jpg|jpeg|gif|webp|svg)(?:[?\w=&#-]*))', re.IGNORECASE)
        
        def download_raw_url(match):
            nonlocal images_downloaded
            raw_url = match.group(1)
            img_url = raw_url.replace('\\_', '_').replace('\\*', '*').replace('\\[', '[').replace('\\]', ']')
            filename = download_and_save_image(img_url, attachments_dir, page_url)
            if filename:
                images_downloaded += 1
                return f"![[attachments/{filename}]]"
            return match.group(0)

        md_content = raw_url_pattern.sub(download_raw_url, md_content)
        
        css_pattern = re.compile(r'^(?:@[a-zA-Z0-9_.-]+.*?|\w*\.[a-zA-Z0-9_.-]+.*?)\{[\s\S]*?\}', re.MULTILINE)
        md_content = css_pattern.sub('', md_content)
        md_content = re.sub(r'\n{3,}', '\n\n', md_content).strip()

        md_content = re.sub(
            r'!\[.*?\]\(\s*OBS_IMG_PLACEHOLDER_(.*?)\s*\)',
            r'![[attachments/\1]]',
            md_content
        )
        md_content = re.sub(
            r'<img[^>]*src="OBS_IMG_PLACEHOLDER_(.*?)"[^>]*>',
            r'![[attachments/\1]]',
            md_content
        )
        
        note_title, ai_tags, summary_text = get_note_metadata(md_content, "HTML", md_content)
        note_tags.extend(["#media/webclip"] + ai_tags)
        note_source, note_body = "clipboard-web", md_content
        print(f"  -> Downloaded {images_downloaded} embedded image(s) to '{attachments_dir}'")

    elif clipboard_type == "TEXT":
        print("Detected text in clipboard. Creating new note in 'Inbox/'.")
        note_title, ai_tags, summary_text = get_note_metadata(content, "TEXT", content)
        note_tags.extend(ai_tags)
        note_source, note_body = "clipboard", content

    # ---------------- 集中执行文件落地（唯一的一处写入逻辑） ----------------
    if note_title:
        timestamp = datetime.datetime.now().strftime('%H%M%S')
        safe_base_title = re.sub(r'[\\/*?:"<>|#]', '', note_title).strip() or f"Clip_{timestamp}"
        
        filename = f"{safe_base_title}.md"
        target_path = os.path.join(inbox_dir, filename)
        if os.path.exists(target_path):
            target_path = os.path.join(inbox_dir, f"{safe_base_title}_{timestamp}.md")

        tags_str = '", "'.join(note_tags)
        frontmatter = f"---\ncreated: {date_str}\nupdated: {date_str}\nsources: [\"{note_source}\"]\naliases: [\"{safe_base_title}\"]\ntags: [\"{tags_str}\"]\n---\n\n{summary_text}{note_body}\n"
        
        try:
            with open(target_path, 'w', encoding='utf-8') as f:
                f.write(frontmatter)
            print(f"  -> Note saved to '{target_path}'")
        except Exception as e:
            print(f"Error saving text note: {e}")

if __name__ == "__main__":
    main()
