import time
import jieba
import jieba.posseg as pseg
import re
from collections import Counter
import docx
import pdfplumber
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
from snownlp import SnowNLP

# Global dictionary to store progress
# Key: request_id, Value: {"status": "processing", "progress": 0, "message": "..."}
ANALYSIS_PROGRESS = {}

def update_progress(request_id, progress, message):
    """Helper to update progress if request_id is provided"""
    if request_id:
        ANALYSIS_PROGRESS[request_id] = {
            "status": "processing",
            "progress": progress,
            "message": message
        }

def read_file_content(file_path, request_id=None):
    """读取文件内容"""
    print(f"[INFO] Reading file: {file_path}")
    update_progress(request_id, 5, "正在识别文件类型...")
    
    file_ext = file_path.lower()
    
    if file_ext.endswith('.docx'):
        doc = docx.Document(file_path)
        update_progress(request_id, 20, "正在读取 Word 文档...")
        return '\n'.join([para.text for para in doc.paragraphs])
    elif file_ext.endswith('.pdf'):
        text = []
        try:
            with pdfplumber.open(file_path) as pdf:
                total_pages = len(pdf.pages)
                print(f"[INFO] PDF Total Pages: {total_pages}")
                update_progress(request_id, 10, f"PDF 共 {total_pages} 页，开始读取...")
                
                # Time limit strategy: Stop after 15 seconds to prevent timeout
                start_time = time.time()
                time_limit = 15
                
                for i, page in enumerate(pdf.pages):
                    # Check time limit
                    elapsed = time.time() - start_time
                    if elapsed > time_limit:
                        print(f"[WARN] Time limit reached ({time_limit}s). Stopping at page {i+1}.")
                        break
                    
                    # Update progress every 5 pages or so
                    if i % 5 == 0:
                        # Map page reading to 10% - 60% of total progress
                        # If total_pages is huge, we just cap at 60%
                        percent = 10 + min(50, int((i / total_pages) * 50))
                        update_progress(request_id, percent, f"正在读取第 {i+1}/{total_pages} 页...")

                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
                        # Debug first page to verify content
                        if i == 0:
                            preview = page_text[:100].replace('\n', ' ')
                            print(f"[DEBUG] Page 1 Preview: {preview}")
                    else:
                        # Log but don't stop - some pages might be empty
                        pass
                        
                    if i % 10 == 0:
                        print(f"[INFO] Processed page {i+1}/{total_pages}")
                        
        except Exception as e:
            print(f"[ERROR] PDF reading failed: {e}")
            raise e
            
        content = '\n'.join(text)
        update_progress(request_id, 60, "PDF 读取完成，正在校验内容...")
        
        if not content.strip():
            print("[WARN] PDF content is empty after extraction.")
            # Don't fail, return empty string or specific message handled by caller
            # But to be helpful, we return a message that will be part of the word cloud if not handled
            return "警告：无法从该 PDF 提取文本。这可能是扫描版（图片）PDF，或者使用了特殊编码。"
        return content
    elif file_ext.endswith('.epub'):
        update_progress(request_id, 20, "正在读取 eBook (EPUB)...")
        try:
            # ebooklib usually warns about something, ignore warnings if possible or just proceed
            book = epub.read_epub(file_path)
            text_content = []
            
            # Get all items as a list to avoid iterator exhaustion issues
            items = list(book.get_items())
            total_items = len(items)
            print(f"[INFO] EPUB Total Items: {total_items}")
            
            count = 0
            for item in items:
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    count += 1
                    # Update progress occasionally
                    if count % 5 == 0:
                         update_progress(request_id, 20 + int((count / total_items) * 40), f"正在解析章节 {count}...")
                         
                    # Use BeautifulSoup to strip HTML tags
                    # item.get_content() returns bytes, BS4 handles it
                    try:
                        content_bytes = item.get_content()
                        soup = BeautifulSoup(content_bytes, 'html.parser')
                        text = soup.get_text(separator=' ', strip=True)
                        if text:
                            text_content.append(text)
                    except Exception as inner_e:
                        print(f"[WARN] Failed to parse item {item.get_name()}: {inner_e}")
            
            content = '\n'.join(text_content)
            update_progress(request_id, 60, "EPUB 读取完成，正在校验内容...")
            return content
        except Exception as e:
            print(f"[WARN] EbookLib failed: {e}. Trying fallback ZIP extraction...")
            # Fallback: Treat as ZIP
            try:
                import zipfile
                text_content = []
                with zipfile.ZipFile(file_path, 'r') as z:
                    # Find HTML/XHTML files
                    html_files = [n for n in z.namelist() if n.lower().endswith(('.html', '.xhtml', '.htm'))]
                    print(f"[INFO] Fallback ZIP: Found {len(html_files)} HTML files")
                    
                    total_files = len(html_files)
                    for idx, fname in enumerate(html_files):
                        if idx % 5 == 0:
                             update_progress(request_id, 20 + int((idx / total_files) * 40), f"正在解析文件 {idx+1}/{total_files}...")
                             
                        with z.open(fname) as f:
                            content_bytes = f.read()
                            soup = BeautifulSoup(content_bytes, 'html.parser')
                            text = soup.get_text(separator=' ', strip=True)
                            if text:
                                text_content.append(text)
                                
                content = '\n'.join(text_content)
                update_progress(request_id, 60, "EPUB (ZIP模式) 读取完成...")
                return content
            except Exception as zip_e:
                print(f"[ERROR] All EPUB reading methods failed. EbookLib: {e}, Zip: {zip_e}")
                raise Exception(f"EPUB 解析失败 (标准模式: {str(e)}, 兼容模式: {str(zip_e)})")
    else:
        # 默认尝试utf-8读取，失败尝试gbk
        update_progress(request_id, 20, "正在读取文本文件...")
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()

def calculate_frequency(text, top_k=20, request_id=None):
    """
    统计文本词频、词性及情感分析
    """
    update_progress(request_id, 65, "正在进行文本预处理...")
    
    if not text:
        return {"top_words": [], "all_words": [], "total_count": 0, "pos_stats": [], "sentiment": {}}

    text = text.strip()
    
    # 情感分析
    update_progress(request_id, 70, "正在进行情感分析...")
    try:
        s = SnowNLP(text)
        sentiment_score = s.sentiments  # 0-1, 越接近1越积极
        
        if sentiment_score > 0.6:
            sentiment_label = "积极"
        elif sentiment_score < 0.4:
            sentiment_label = "消极"
        else:
            sentiment_label = "中性"
            
        sentiment_data = {
            "score": round(sentiment_score, 2),
            "label": sentiment_label
        }
    except Exception:
        sentiment_data = {"score": 0.5, "label": "未知"}
    
    # 使用 jieba.posseg 进行词性标注分词
    update_progress(request_id, 80, "正在进行智能分词与词性标注...")
    words = pseg.cut(text)
    
    filtered_words = []
    pos_counter = Counter()
    
    # 词性映射表 (简化版)
    pos_map = {
        'n': '名词', 'v': '动词', 'a': '形容词', 'd': '副词',
        'r': '代词', 'm': '数词', 'q': '量词', 'p': '介词',
        'c': '连词', 'u': '助词', 'xc': '其他', 'w': '标点'
    }

    update_progress(request_id, 90, "正在统计词频...")
    for w, flag in words:
        w = w.strip()
        # 过滤规则
        if len(w) < 2:
            continue
        # 简单过滤非中文 (可选)
        if not re.search(r'[\u4e00-\u9fa5]', w):
            continue
            
        filtered_words.append(w)
        
        # 统计词性 (取主要词性，如 'n', 'v')
        main_flag = flag[0]
        pos_name = pos_map.get(main_flag, '其他')
        pos_counter[pos_name] += 1
        
    # 统计词频
    update_progress(request_id, 95, "正在生成最终报表...")
    counter = Counter(filtered_words)
    top_words = counter.most_common(top_k)
    all_words = counter.most_common()
    
    # 词性统计格式化
    pos_stats = [{"name": k, "value": v} for k, v in pos_counter.items()]
    
    update_progress(request_id, 100, "分析完成！")
    
    return {
        "top_words": top_words,
        "all_words": all_words,
        "total_count": len(filtered_words),
        "pos_stats": pos_stats,
        "sentiment": sentiment_data
    }
