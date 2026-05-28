import os
import re
import chardet
from pathlib import Path
from typing import Dict, List, Tuple, Optional


EXTENSION_TO_COMMENT = {
    '.py': ['#'],
    '.js': ['//', '/*'],
    '.jsx': ['//', '/*'],
    '.ts': ['//', '/*'],
    '.tsx': ['//', '/*'],
    '.java': ['//', '/*'],
    '.c': ['//', '/*'],
    '.cpp': ['//', '/*'],
    '.h': ['//', '/*'],
    '.hpp': ['//', '/*'],
    '.go': ['//', '/*'],
    '.rs': ['//', '/*'],
    '.rb': ['#'],
    '.php': ['//', '/*'],
    '.swift': ['//', '/*'],
    '.kt': ['//', '/*'],
    '.scala': ['//', '/*'],
    '.sh': ['#'],
    '.bash': ['#'],
    '.zsh': ['#'],
    '.css': ['/*'],
    '.scss': ['//', '/*'],
    '.vue': ['//', '/*'],
    '.svelte': ['//', '/*'],
}

LICENSE_FILENAMES = {
    'LICENSE', 'LICENSE.txt', 'LICENSE.md', 'License', 'License.txt',
    'LICENCE', 'LICENCE.txt', 'COPYING', 'COPYING.txt', 'COPYING.md',
    'MIT-LICENSE', 'LICENSE-MIT', 'LICENSE-APACHE', 'LICENSE-GPL',
    'LICENSE-GPLv2', 'LICENSE-GPLv3', 'LICENSE-BSD', 'License.rst'
}

MAX_HEADER_LINES = 100

EXCLUDE_DIRS = {
    '.git', '.svn', '.hg', '.DS_Store', '__pycache__', 'node_modules',
    'venv', 'env', '.venv', '.env', 'dist', 'build', 'target',
    '.idea', '.vscode', '.gradle', '.tox', '.pytest_cache'
}

OVERLORD_CLAUSE_KEYWORDS = [
    '不得用于商业',
    '不得用于盈利',
    '不得商业使用',
    '不得商业用途',
    '禁止商业',
    '禁止盈利',
    '不可商用',
    '不允许商用',
    '非商业用途',
    '非商业使用',
    '仅供学习',
    '仅供研究',
    '仅供个人',
    '仅供非商业',
    '最终解释权',
    '解释权归',
    '保留最终解释',
    '所有权利保留',
    '保留一切权利',
    '最终决定权',
    '修改权归',
    '解释权属于',
    '未经授权不得',
    '未经许可不得',
    '未经允许不得',
    '不得擅自',
    '不得私自',
    '必须经过同意',
    '必须经过授权',
    '必须经过许可',
    '不得用于赚钱',
    '不得用于牟利',
    '不得销售',
    '不得出售',
    '禁止销售',
    '禁止出售',
    '不得二次销售',
    '不得转售',
    '禁止转售',
    '商业用途需授权',
    '商业使用需授权',
    '商业用途需许可',
    '商用需授权',
    '商用需许可',
    '商用请联系',
    '商业使用请联系',
    '不得用于商业用途',
    '不得用于商业目的',
    '禁止用于商业',
    '禁止用于盈利',
    '不得用于经营',
    '禁止用于经营',
    '不得用于商业活动',
    '免费软件禁止商用',
    '免费使用禁止销售',
    '个人使用不得商用',
]


def read_file_with_encoding(file_path: str) -> str:
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            encoding = result['encoding'] or 'utf-8'
            
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, TypeError):
            pass
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception:
            return ''
    except Exception:
        return ''


def extract_block_comment(content: str, comment_start: str, comment_end: str) -> str:
    pattern = rf'{re.escape(comment_start)}.*?{re.escape(comment_end)}'
    matches = re.findall(pattern, content, re.DOTALL)
    return '\n'.join(matches)


def extract_line_comments(content: str, comment_prefix: str) -> str:
    lines = content.split('\n')
    comment_lines = []
    in_header = True
    blank_count = 0
    
    for i, line in enumerate(lines[:MAX_HEADER_LINES]):
        stripped = line.strip()
        
        if not stripped:
            blank_count += 1
            if blank_count > 3:
                in_header = False
                break
            continue
        else:
            blank_count = 0
            
        if stripped.startswith(comment_prefix):
            comment_lines.append(stripped.lstrip(comment_prefix).strip())
        else:
            if i > 5:
                break
    
    return '\n'.join(comment_lines)


def extract_header_license(file_path: str) -> Tuple[str, str]:
    ext = Path(file_path).suffix.lower()
    
    if ext not in EXTENSION_TO_COMMENT:
        return '', ''
    
    content = read_file_with_encoding(file_path)
    if not content:
        return '', ''
    
    extracted_text = []
    
    if '/*' in EXTENSION_TO_COMMENT[ext]:
        block_comment = extract_block_comment(content, '/*', '*/')
        if block_comment:
            extracted_text.append(block_comment)
    
    if '//' in EXTENSION_TO_COMMENT[ext]:
        line_comments = extract_line_comments(content, '//')
        if line_comments:
            extracted_text.append(line_comments)
    
    if '#' in EXTENSION_TO_COMMENT[ext]:
        line_comments = extract_line_comments(content, '#')
        if line_comments:
            extracted_text.append(line_comments)
    
    combined = '\n'.join(extracted_text)
    
    license_keywords = ['license', 'copyright', 'mit', 'gpl', 'apache', 
                        'bsd', 'mozilla', 'lgpl', 'agpl', 'copyleft',
                        'permission', 'warranty', 'distribute', 'redistribute']
    
    has_license_info = any(keyword in combined.lower() for keyword in license_keywords)
    
    if has_license_info and len(combined) > 20:
        return combined, 'header'
    return '', ''


def is_license_file(filename: str) -> bool:
    name = os.path.basename(filename)
    return name in LICENSE_FILENAMES or any(
        name.lower().startswith(lic.lower()) for lic in ['license', 'licence', 'copying']
    )


def scan_directory(root_dir: str) -> Dict[str, Dict]:
    results = {
        'license_files': [],
        'source_files_with_license': [],
        'total_files_scanned': 0,
        'total_dirs_scanned': 0
    }
    
    root_path = Path(root_dir)
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Directory does not exist: {root_dir}")
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        results['total_dirs_scanned'] += 1
        
        for filename in filenames:
            file_path = os.path.join(dirpath, filename)
            results['total_files_scanned'] += 1
            
            if is_license_file(filename):
                content = read_file_with_encoding(file_path)
                if content and len(content.strip()) > 10:
                    relative_path = os.path.relpath(file_path, root_dir)
                    results['license_files'].append({
                        'file_path': relative_path,
                        'full_path': file_path,
                        'content': content,
                        'source': 'license_file'
                    })
                continue
            
            ext = Path(filename).suffix.lower()
            if ext in EXTENSION_TO_COMMENT:
                try:
                    header_text, source = extract_header_license(file_path)
                    if header_text and len(header_text.strip()) > 20:
                        relative_path = os.path.relpath(file_path, root_dir)
                        results['source_files_with_license'].append({
                            'file_path': relative_path,
                            'full_path': file_path,
                            'content': header_text,
                            'source': source
                        })
                except Exception:
                    continue
    
    return results


def get_all_license_texts(scan_result: Dict) -> List[Dict]:
    all_licenses = []
    all_licenses.extend(scan_result.get('license_files', []))
    all_licenses.extend(scan_result.get('source_files_with_license', []))
    return all_licenses


def extract_comment_from_line(line: str, ext: str) -> Optional[str]:
    comment_prefixes = EXTENSION_TO_COMMENT.get(ext.lower(), [])
    
    stripped = line.strip()
    for prefix in comment_prefixes:
        if prefix == '/*':
            if '/*' in stripped:
                start_idx = stripped.find('/*')
                end_idx = stripped.find('*/', start_idx)
                if end_idx != -1:
                    return stripped[start_idx + 2:end_idx].strip()
                else:
                    return stripped[start_idx + 2:].strip()
        elif stripped.startswith(prefix):
            return stripped[len(prefix):].strip()
    
    return None


def check_overlord_clauses_in_file(file_path: str, root_dir: str) -> List[Dict]:
    findings = []
    
    ext = Path(file_path).suffix.lower()
    if ext not in EXTENSION_TO_COMMENT:
        return findings
    
    content = read_file_with_encoding(file_path)
    if not content:
        return findings
    
    lines = content.split('\n')
    relative_path = os.path.relpath(file_path, root_dir)
    
    for line_num, line in enumerate(lines, 1):
        comment_text = extract_comment_from_line(line, ext)
        if not comment_text:
            continue
        
        matched_keywords = []
        for keyword in OVERLORD_CLAUSE_KEYWORDS:
            if keyword in comment_text:
                matched_keywords.append(keyword)
        
        if matched_keywords:
            findings.append({
                'file_path': relative_path,
                'line_number': line_num,
                'matched_keywords': matched_keywords,
                'line_content': line.strip(),
                'comment_text': comment_text
            })
    
    return findings


def scan_for_overlord_clauses(root_dir: str, scan_result: Dict) -> List[Dict]:
    all_findings = []
    root_path = Path(root_dir)
    
    if not root_path.exists() or not root_path.is_dir():
        return all_findings
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        
        for filename in filenames:
            file_path = os.path.join(dirpath, filename)
            ext = Path(filename).suffix.lower()
            
            if ext in EXTENSION_TO_COMMENT:
                try:
                    findings = check_overlord_clauses_in_file(file_path, root_dir)
                    all_findings.extend(findings)
                except Exception:
                    continue
    
    return all_findings


def scan_directory(root_dir: str) -> Dict[str, Dict]:
    results = {
        'license_files': [],
        'source_files_with_license': [],
        'total_files_scanned': 0,
        'total_dirs_scanned': 0,
        'overlord_clauses': []
    }
    
    root_path = Path(root_dir)
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Directory does not exist: {root_dir}")
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        results['total_dirs_scanned'] += 1
        
        for filename in filenames:
            file_path = os.path.join(dirpath, filename)
            results['total_files_scanned'] += 1
            
            if is_license_file(filename):
                content = read_file_with_encoding(file_path)
                if content and len(content.strip()) > 10:
                    relative_path = os.path.relpath(file_path, root_dir)
                    results['license_files'].append({
                        'file_path': relative_path,
                        'full_path': file_path,
                        'content': content,
                        'source': 'license_file'
                    })
                continue
            
            ext = Path(filename).suffix.lower()
            if ext in EXTENSION_TO_COMMENT:
                try:
                    header_text, source = extract_header_license(file_path)
                    if header_text and len(header_text.strip()) > 20:
                        relative_path = os.path.relpath(file_path, root_dir)
                        results['source_files_with_license'].append({
                            'file_path': relative_path,
                            'full_path': file_path,
                            'content': header_text,
                            'source': source
                        })
                    
                    overlord_findings = check_overlord_clauses_in_file(file_path, root_dir)
                    results['overlord_clauses'].extend(overlord_findings)
                except Exception:
                    continue
    
    return results


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        result = scan_directory(sys.argv[1])
        print(f"Scanned {result['total_files_scanned']} files in {result['total_dirs_scanned']} directories")
        print(f"Found {len(result['license_files'])} LICENSE files")
        print(f"Found {len(result['source_files_with_license'])} source files with license headers")
        print(f"Found {len(result.get('overlord_clauses', []))} overlord clause issues")
        for issue in result.get('overlord_clauses', [])[:5]:
            print(f"  - {issue['file_path']}:{issue['line_number']} -> {issue['matched_keywords']}")
    else:
        print("Usage: python license_parser.py <directory>")
