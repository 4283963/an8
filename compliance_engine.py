from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from vector_search import get_license_category


LICENSE_COMPATIBILITY = {
    'Copyleft (Strong)': {
        'Copyleft (Strong)': True,
        'Copyleft (Weak/Limited)': True,
        'Permissive': True,
        'Commercial/Proprietary': False,
        'Creative Commons / Content': 'Caution',
        'Other': 'Caution'
    },
    'Copyleft (Weak/Limited)': {
        'Copyleft (Strong)': False,
        'Copyleft (Weak/Limited)': True,
        'Permissive': True,
        'Commercial/Proprietary': 'Caution',
        'Creative Commons / Content': 'Caution',
        'Other': 'Caution'
    },
    'Permissive': {
        'Copyleft (Strong)': False,
        'Copyleft (Weak/Limited)': True,
        'Permissive': True,
        'Commercial/Proprietary': True,
        'Creative Commons / Content': True,
        'Other': 'Caution'
    },
    'Commercial/Proprietary': {
        'Copyleft (Strong)': False,
        'Copyleft (Weak/Limited)': 'Caution',
        'Permissive': True,
        'Commercial/Proprietary': True,
        'Creative Commons / Content': 'Caution',
        'Other': 'Caution'
    },
    'Creative Commons / Content': {
        'Copyleft (Strong)': 'Caution',
        'Copyleft (Weak/Limited)': 'Caution',
        'Permissive': True,
        'Commercial/Proprietary': 'Caution',
        'Creative Commons / Content': True,
        'Other': 'Caution'
    },
    'Other': {
        'Copyleft (Strong)': 'Caution',
        'Copyleft (Weak/Limited)': 'Caution',
        'Permissive': 'Caution',
        'Commercial/Proprietary': 'Caution',
        'Creative Commons / Content': 'Caution',
        'Other': 'Caution'
    }
}


SPECIFIC_LICENSE_RULES = {
    'GNU Affero General Public License v3.0 (AGPL-3.0)': {
        'requires_network_disclosure': True,
        'incompatible_with': ['Commercial/Proprietary'],
    },
    'GNU General Public License v3.0 (GPL-3.0)': {
        'viral': True,
        'incompatible_with': ['Apache License 2.0', 'Commercial/Proprietary'],
    },
    'GNU General Public License v2.0 (GPL-2.0)': {
        'viral': True,
        'incompatible_with': ['Apache License 2.0', 'GNU General Public License v3.0 (GPL-3.0)'],
    },
    'Apache License 2.0': {
        'patent_grant': True,
        'incompatible_with': ['GNU General Public License v2.0 (GPL-2.0)'],
    }
}


def check_license_compatibility(license1_name: str, license2_name: str) -> Dict:
    category1 = get_license_category(license1_name)
    category2 = get_license_category(license2_name)
    
    if license1_name == license2_name:
        return {
            'compatible': True,
            'level': 'Compatible',
            'message': f'{license1_name} is self-compatible',
            'severity': 'info'
        }
    
    if license1_name in SPECIFIC_LICENSE_RULES:
        rules = SPECIFIC_LICENSE_RULES[license1_name]
        if license2_name in rules.get('incompatible_with', []) or category2 in rules.get('incompatible_with', []):
            return {
                'compatible': False,
                'level': 'Incompatible',
                'message': f'{license1_name} is specifically incompatible with {license2_name}',
                'severity': 'error'
            }
    
    if license2_name in SPECIFIC_LICENSE_RULES:
        rules = SPECIFIC_LICENSE_RULES[license2_name]
        if license1_name in rules.get('incompatible_with', []) or category1 in rules.get('incompatible_with', []):
            return {
                'compatible': False,
                'level': 'Incompatible',
                'message': f'{license2_name} is specifically incompatible with {license1_name}',
                'severity': 'error'
            }
    
    compatibility = LICENSE_COMPATIBILITY.get(category1, {}).get(category2, 'Caution')
    
    if compatibility is True:
        return {
            'compatible': True,
            'level': 'Compatible',
            'message': f'{license1_name} ({category1}) is generally compatible with {license2_name} ({category2})',
            'severity': 'info'
        }
    elif compatibility is False:
        return {
            'compatible': False,
            'level': 'Incompatible',
            'message': f'{license1_name} ({category1}) is generally incompatible with {license2_name} ({category2})',
            'severity': 'error'
        }
    else:
        return {
            'compatible': None,
            'level': 'Caution',
            'message': f'Compatibility between {license1_name} ({category1}) and {license2_name} ({category2}) requires legal review',
            'severity': 'warning'
        }


def analyze_compliance(identified_licenses: List[Dict]) -> Dict:
    if not identified_licenses:
        return {
            'status': 'unknown',
            'summary': 'No licenses identified in the codebase',
            'issues': [],
            'recommendations': ['Ensure all files have proper license declarations']
        }
    
    unique_licenses = set()
    license_files = defaultdict(list)
    license_categories = defaultdict(list)
    
    for item in identified_licenses:
        license_name = item.get('license_name', 'Unknown')
        file_path = item.get('file_path', 'unknown')
        unique_licenses.add(license_name)
        license_files[license_name].append(file_path)
        category = get_license_category(license_name)
        license_categories[category].append(license_name)
    
    issues = []
    warnings = []
    compatible = True
    
    license_list = list(unique_licenses)
    for i in range(len(license_list)):
        for j in range(i + 1, len(license_list)):
            result = check_license_compatibility(license_list[i], license_list[j])
            if result['severity'] == 'error':
                issues.append({
                    'type': 'conflict',
                    'licenses': [license_list[i], license_list[j]],
                    'message': result['message'],
                    'files': [
                        {'license': license_list[i], 'files': license_files[license_list[i]][:3]},
                        {'license': license_list[j], 'files': license_files[license_list[j]][:3]}
                    ]
                })
                compatible = False
            elif result['severity'] == 'warning':
                warnings.append({
                    'type': 'caution',
                    'licenses': [license_list[i], license_list[j]],
                    'message': result['message']
                })
    
    has_copyleft_strong = any('Copyleft (Strong)' in cat for cat in license_categories)
    has_commercial = any('Commercial/Proprietary' in cat for cat in license_categories)
    
    if has_copyleft_strong and has_commercial:
        issues.append({
            'type': 'critical_conflict',
            'message': 'Strong copyleft licenses (like GPL/AGPL) cannot be combined with proprietary/commercial code without open-sourcing the entire codebase',
            'severity': 'critical'
        })
        compatible = False
    
    recommendations = []
    
    if has_copyleft_strong:
        gpl_licenses = [l for l in license_list if 'GPL' in l or 'AGPL' in l]
        for l in gpl_licenses:
            if 'AGPL' in l:
                recommendations.append(f'AGPL license detected ({l}): If this software is used over a network (SaaS), you must provide source code to users')
            else:
                recommendations.append(f'GPL license detected ({l}): Ensure all derivative works are also open-sourced under GPL')
    
    if 'Apache License 2.0' in license_list and any('GPL-2.0' in l or 'GPLv2' in l for l in license_list):
        issues.append({
            'type': 'specific_conflict',
            'message': 'Apache License 2.0 is incompatible with GPL v2.0',
            'severity': 'error'
        })
        compatible = False
    
    if len(unique_licenses) > 5:
        warnings.append({
            'type': 'many_licenses',
            'message': f'Detected {len(unique_licenses)} different licenses - this complexity may increase compliance risk'
        })
    
    unknown_licenses = [l for l in license_list if get_license_category(l) == 'Other']
    if unknown_licenses:
        recommendations.append(f'Unrecognized licenses detected: {", ".join(unknown_licenses[:3])}. Recommend legal review.')
    
    summary_parts = []
    if compatible and not warnings:
        status = 'compliant'
        summary_parts.append(f'License compliance check PASSED')
    elif compatible and warnings:
        status = 'warnings'
        summary_parts.append(f'License compliance check PASSED with warnings')
    else:
        status = 'non_compliant'
        summary_parts.append(f'License compliance check FAILED')
    
    summary_parts.append(f'Detected {len(unique_licenses)} unique license(s) across {len(identified_licenses)} file(s)')
    
    for category, licenses in license_categories.items():
        if licenses:
            summary_parts.append(f'- {category}: {len(set(licenses))} license(s)')
    
    return {
        'status': status,
        'summary': '. '.join(summary_parts),
        'unique_licenses': list(unique_licenses),
        'license_categories': dict(license_categories),
        'license_files': dict(license_files),
        'issues': issues,
        'warnings': warnings,
        'recommendations': recommendations,
        'total_files': len(identified_licenses)
    }


def generate_compliance_report(scan_result: Dict, identified_licenses: List[Dict]) -> Dict:
    compliance_result = analyze_compliance(identified_licenses)
    
    overlord_clauses = scan_result.get('overlord_clauses', [])
    
    if overlord_clauses:
        compliance_result['warnings'] = compliance_result.get('warnings', [])
        compliance_result['warnings'].append({
            'type': 'overlord_clauses',
            'message': f'Detected {len(overlord_clauses)} potential overlord clauses (unusual license restrictions) in code comments'
        })
        
        compliance_result['recommendations'] = compliance_result.get('recommendations', [])
        compliance_result['recommendations'].append(
            'Detected custom license restrictions in comments - these may conflict with standard open source licenses and require legal review'
        )
        
        if len(overlord_clauses) > 0:
            if compliance_result['status'] == 'compliant':
                compliance_result['status'] = 'warnings'
                compliance_result['summary'] = 'License compliance check PASSED with warnings. ' + compliance_result['summary']
    
    report = {
        'scan_summary': {
            'total_files_scanned': scan_result.get('total_files_scanned', 0),
            'total_dirs_scanned': scan_result.get('total_dirs_scanned', 0),
            'license_files_found': len(scan_result.get('license_files', [])),
            'source_files_with_headers': len(scan_result.get('source_files_with_license', [])),
            'overlord_clauses_found': len(overlord_clauses),
        },
        'license_detection': {
            'total_licenses_identified': len(identified_licenses),
            'licenses': identified_licenses
        },
        'overlord_clauses': overlord_clauses,
        'compliance_analysis': compliance_result,
        'generated_at': None
    }
    
    from datetime import datetime
    report['generated_at'] = datetime.now().isoformat()
    
    return report


def format_report_for_display(report: Dict) -> str:
    lines = []
    lines.append("=" * 60)
    lines.append("OPEN SOURCE LICENSE COMPLIANCE REPORT")
    lines.append("=" * 60)
    lines.append(f"Generated: {report.get('generated_at', 'N/A')}")
    lines.append("")
    
    lines.append("SCAN SUMMARY")
    lines.append("-" * 40)
    scan = report.get('scan_summary', {})
    lines.append(f"Total files scanned: {scan.get('total_files_scanned', 0)}")
    lines.append(f"Total directories scanned: {scan.get('total_dirs_scanned', 0)}")
    lines.append(f"License files found: {scan.get('license_files_found', 0)}")
    lines.append(f"Source files with license headers: {scan.get('source_files_with_headers', 0)}")
    lines.append(f"Potential overlord clauses found: {scan.get('overlord_clauses_found', 0)}")
    lines.append("")
    
    overlord_clauses = report.get('overlord_clauses', [])
    if overlord_clauses:
        lines.append("UNKNOWN LEGAL RISK WARNINGS (OVERLORD CLAUSES)")
        lines.append("-" * 40)
        lines.append("Detected potential custom license restrictions in code comments:")
        lines.append("")
        for i, clause in enumerate(overlord_clauses, 1):
            keywords = ', '.join(clause.get('matched_keywords', []))
            lines.append(f"{i}. File: {clause.get('file_path', 'unknown')}")
            lines.append(f"   Line: {clause.get('line_number', 'unknown')}")
            lines.append(f"   Matched: {keywords}")
            lines.append(f"   Comment: {clause.get('comment_text', '')[:100]}...")
            lines.append("")
    
    compliance = report.get('compliance_analysis', {})
    lines.append("COMPLIANCE STATUS")
    lines.append("-" * 40)
    status = compliance.get('status', 'unknown').upper()
    lines.append(f"Status: {status}")
    lines.append(f"Summary: {compliance.get('summary', '')}")
    lines.append("")
    
    issues = compliance.get('issues', [])
    if issues:
        lines.append("ISSUES FOUND")
        lines.append("-" * 40)
        for i, issue in enumerate(issues, 1):
            lines.append(f"{i}. [{issue.get('severity', 'error').upper()}] {issue.get('message', '')}")
        lines.append("")
    
    warnings = compliance.get('warnings', [])
    if warnings:
        lines.append("WARNINGS")
        lines.append("-" * 40)
        for i, warning in enumerate(warnings, 1):
            lines.append(f"{i}. [WARNING] {warning.get('message', '')}")
        lines.append("")
    
    recommendations = compliance.get('recommendations', [])
    if recommendations:
        lines.append("RECOMMENDATIONS")
        lines.append("-" * 40)
        for i, rec in enumerate(recommendations, 1):
            lines.append(f"{i}. {rec}")
        lines.append("")
    
    lines.append("DETECTED LICENSES")
    lines.append("-" * 40)
    for lic, files in compliance.get('license_files', {}).items():
        category = get_license_category(lic)
        lines.append(f"- {lic} [{category}]")
        lines.append(f"  Files: {len(files)} file(s)")
        for f in files[:3]:
            lines.append(f"    - {f}")
        if len(files) > 3:
            lines.append(f"    - ... and {len(files) - 3} more")
    
    return "\n".join(lines)


if __name__ == '__main__':
    test_licenses = [
        {'license_name': 'MIT License', 'file_path': 'src/utils.js'},
        {'license_name': 'Apache License 2.0', 'file_path': 'lib/core.py'},
        {'license_name': 'GNU General Public License v3.0 (GPL-3.0)', 'file_path': 'src/main.py'},
    ]
    
    result = analyze_compliance(test_licenses)
    print("Compliance Analysis Result:")
    print(f"Status: {result['status']}")
    print(f"Summary: {result['summary']}")
    print(f"Issues: {len(result['issues'])}")
    print(f"Warnings: {len(result['warnings'])}")
