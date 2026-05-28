import os
import gradio as gr
from typing import Dict, List
import tempfile
import shutil

from license_parser import scan_directory, get_all_license_texts
from vector_search import LicenseVectorSearch, get_license_category, OPEN_SOURCE_LICENSES
from compliance_engine import analyze_compliance, generate_compliance_report, format_report_for_display


searcher = LicenseVectorSearch()


def initialize_vector_db():
    global searcher
    try:
        searcher.initialize()
        return True, f"Vector database initialized with {len(OPEN_SOURCE_LICENSES)} licenses"
    except Exception as e:
        return False, f"Failed to initialize vector database: {str(e)}"


def process_directory(directory_path: str, similarity_threshold: float = 0.65):
    if not directory_path or not os.path.exists(directory_path):
        return {
            "error": "Please provide a valid directory path",
            "scan_result": None,
            "identified_licenses": [],
            "compliance_report": None,
            "formatted_report": "Error: Invalid directory path"
        }
    
    try:
        scan_result = scan_directory(directory_path)
    except Exception as e:
        return {
            "error": f"Failed to scan directory: {str(e)}",
            "scan_result": None,
            "identified_licenses": [],
            "compliance_report": None,
            "formatted_report": f"Error scanning directory: {str(e)}"
        }
    
    all_licenses = get_all_license_texts(scan_result)
    
    if not all_licenses:
        return {
            "error": None,
            "scan_result": scan_result,
            "identified_licenses": [],
            "compliance_report": None,
            "formatted_report": "No license files or headers found in the directory"
        }
    
    texts = [lic['content'] for lic in all_licenses]
    
    try:
        results = searcher.batch_identify(texts, threshold=similarity_threshold)
    except Exception as e:
        return {
            "error": f"Failed to identify licenses: {str(e)}",
            "scan_result": scan_result,
            "identified_licenses": [],
            "compliance_report": None,
            "formatted_report": f"Error identifying licenses: {str(e)}"
        }
    
    identified_licenses = []
    for i, result in enumerate(results):
        if result:
            identified_licenses.append({
                'file_path': all_licenses[i]['file_path'],
                'full_path': all_licenses[i]['full_path'],
                'license_name': result['license_name'],
                'similarity': result['similarity'],
                'confidence': result['confidence'],
                'category': get_license_category(result['license_name']),
                'source': all_licenses[i]['source'],
                'content_preview': all_licenses[i]['content'][:500] + '...' if len(all_licenses[i]['content']) > 500 else all_licenses[i]['content']
            })
        else:
            identified_licenses.append({
                'file_path': all_licenses[i]['file_path'],
                'full_path': all_licenses[i]['full_path'],
                'license_name': 'Unidentified',
                'similarity': 0.0,
                'confidence': 'Low',
                'category': 'Unknown',
                'source': all_licenses[i]['source'],
                'content_preview': all_licenses[i]['content'][:500] + '...' if len(all_licenses[i]['content']) > 500 else all_licenses[i]['content']
            })
    
    compliance_report = generate_compliance_report(scan_result, identified_licenses)
    formatted_report = format_report_for_display(compliance_report)
    
    return {
        "error": None,
        "scan_result": scan_result,
        "identified_licenses": identified_licenses,
        "compliance_report": compliance_report,
        "formatted_report": formatted_report
    }


def handle_upload(files, similarity_threshold):
    if not files:
        return (
            "No files uploaded",
            [],
            {},
            [],
            ""
        )
    
    with tempfile.TemporaryDirectory() as temp_dir:
        for file in files:
            if hasattr(file, 'name'):
                file_path = file.name
            else:
                file_path = file
            
            rel_path = os.path.basename(file_path)
            dest_path = os.path.join(temp_dir, rel_path)
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            
            if os.path.isfile(file_path):
                shutil.copy2(file_path, dest_path)
        
        result = process_directory(temp_dir, similarity_threshold)
        
        if result.get("error"):
            return (
                result["error"],
                [],
                {},
                [],
                result["formatted_report"]
            )
        
        licenses_df = []
        for lic in result["identified_licenses"]:
            licenses_df.append({
                'File': lic['file_path'],
                'License': lic['license_name'],
                'Category': lic['category'],
                'Confidence': f"{lic['similarity']:.2f} ({lic['confidence']})",
                'Source': lic['source']
            })
        
        overlord_df = []
        overlord_clauses = result.get("compliance_report", {}).get("overlord_clauses", [])
        for clause in overlord_clauses:
            overlord_df.append({
                '文件路径': clause.get('file_path', ''),
                '行号': clause.get('line_number', ''),
                '匹配关键词': ', '.join(clause.get('matched_keywords', [])),
                '行内容': clause.get('line_content', ''),
                '注释文本': clause.get('comment_text', '')
            })
        
        scan_summary = result.get("scan_result", {})
        overlord_count = scan_summary.get('overlord_clauses_found', len(overlord_clauses))
        
        summary_md = f"""
## Scan Summary
- **Total files scanned**: {scan_summary.get('total_files_scanned', 0)}
- **Total directories scanned**: {scan_summary.get('total_dirs_scanned', 0)}
- **License files found**: {scan_summary.get('license_files_found', 0)}
- **Source files with headers**: {scan_summary.get('source_files_with_headers', 0)}
- **⚠️ 未知法律风险提示**: {overlord_count} 处
        """
        
        compliance = result.get("compliance_report", {}).get("compliance_analysis", {})
        status = compliance.get("status", "unknown").upper()
        status_color = "🟢" if status == "COMPLIANT" else "🟡" if status == "WARNINGS" else "🔴"
        
        compliance_md = f"""
{status_color} **Compliance Status: {status}**

{compliance.get('summary', '')}

### Issues Found: {len(compliance.get('issues', []))}
"""
        for i, issue in enumerate(compliance.get('issues', []), 1):
            compliance_md += f"{i}. ❌ {issue.get('message', '')}\n"
        
        if compliance.get('warnings'):
            compliance_md += f"\n### Warnings: {len(compliance.get('warnings', []))}\n"
            for i, warning in enumerate(compliance.get('warnings', []), 1):
                compliance_md += f"{i}. ⚠️ {warning.get('message', '')}\n"
        
        if compliance.get('recommendations'):
            compliance_md += f"\n### Recommendations:\n"
            for i, rec in enumerate(compliance.get('recommendations', []), 1):
                compliance_md += f"{i}. 💡 {rec}\n"
        
        return (
            summary_md,
            licenses_df,
            compliance_md,
            overlord_df,
            result["formatted_report"]
        )


def create_interface():
    with gr.Blocks(title="开源协议合规检查工具", theme=gr.themes.Soft()) as demo:
        gr.Markdown("""
        # 🔍 开源协议合规检查工具
        
        上传代码库文件夹或文件，自动检测开源协议并进行合规性分析。
        
        - **License Parser**: 扫描 LICENSE 文件和源码头部注释
        - **Vector Search**: 基于向量匹配识别协议类型（支持 100+ 种开源协议）
        - **Compliance Engine**: 检测协议冲突（如 GPL 与商用协议混用）
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### ⚙️ 设置")
                similarity_slider = gr.Slider(
                    minimum=0.3,
                    maximum=0.95,
                    value=0.65,
                    step=0.05,
                    label="相似度阈值",
                    info="高于此值才会被识别为有效匹配"
                )
                
                directory_input = gr.Textbox(
                    label="或输入目录路径",
                    placeholder="/path/to/your/codebase"
                )
                
                file_upload = gr.File(
                    file_count="multiple",
                    label="上传文件/文件夹",
                    height=100
                )
                
                scan_btn = gr.Button("🔍 开始扫描", variant="primary", size="lg")
                
                gr.Markdown("---")
                with gr.Accordion("📋 支持的开源协议类型", open=False):
                    license_list = "\n".join([f"- {name}" for name in list(OPEN_SOURCE_LICENSES.keys())[:50]])
                    gr.Markdown(license_list + f"\n- ... 以及其他 {len(OPEN_SOURCE_LICENSES) - 50} 种协议")
            
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.TabItem("📊 扫描结果"):
                        summary_output = gr.Markdown(label="扫描摘要")
                        licenses_table = gr.Dataframe(
                            headers=["File", "License", "Category", "Confidence", "Source"],
                            label="检测到的协议",
                            wrap=True,
                            height=250
                        )
                        compliance_output = gr.Markdown(label="合规分析")
                    
                    with gr.TabItem("⚠️ 未知法律风险提示"):
                        gr.Markdown("""
                        > **提示**: 以下代码注释中检测到可能的自定义限制性条款，可能与标准开源协议冲突，请法务重点关注。
                        """)
                        overlord_table = gr.Dataframe(
                            headers=["文件路径", "行号", "匹配关键词", "行内容", "注释文本"],
                            label="检测到的潜在霸王条款",
                            wrap=True,
                            height=400,
                            interactive=False
                        )
                    
                    with gr.TabItem("📄 详细报告"):
                        report_output = gr.Textbox(
                            label="完整合规报告",
                            lines=25,
                            max_lines=40
                        )
        
        scan_btn.click(
            fn=handle_upload,
            inputs=[file_upload, similarity_slider],
            outputs=[summary_output, licenses_table, compliance_output, overlord_table, report_output]
        )
        
        gr.Markdown("""
        ---
        ### 📌 使用说明
        
        1. **上传文件**: 将代码库中的文件（包括 LICENSE 文件和源码文件）拖拽到上传区域
        2. **或输入目录**: 在文本框中输入本地代码库的绝对路径
        3. **调整阈值**: 根据需要调整相似度匹配阈值
        4. **点击扫描**: 等待扫描完成，查看结果和合规报告
        
        ### ⚠️ 注意事项
        
        - 首次运行会下载 SentenceTransformer 模型，可能需要几分钟
        - 相似度阈值越高，识别越严格但可能漏检；越低则可能误报
        - 本工具仅供参考，最终法律意见请咨询专业法务
        """)
    
    return demo


if __name__ == '__main__':
    print("Initializing vector database...")
    success, msg = initialize_vector_db()
    print(msg)
    
    if success:
        demo = create_interface()
        demo.launch(
            server_name="0.0.0.0",
            server_port=7860,
            share=False,
            show_error=True
        )
    else:
        print("Failed to initialize. Please check your internet connection and try again.")
