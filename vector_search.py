import os
import pickle
import numpy as np
import threading
import fcntl
import hashlib
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from sklearn.metrics.pairwise import cosine_similarity
import weakref


OPEN_SOURCE_LICENSES = {
    "MIT License": """
MIT License

Copyright (c) [year] [copyright holders]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
    """,

    "Apache License 2.0": """
Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/

TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

1. Definitions.

"License" shall mean the terms and conditions for use, reproduction, and distribution as defined by Sections 1 through 9 of this document.

"Licensor" shall mean the copyright owner or entity authorized by the copyright owner that is granting the License.

"Legal Entity" shall mean the union of the acting entity and all other entities that control, are controlled by, or are under common control with that entity.

2. Grant of Copyright License. Subject to the terms and conditions of this License, each Contributor hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright license to reproduce, prepare Derivative Works of, publicly display, publicly perform, sublicense, and distribute the Work and such Derivative Works in Source or Object form.

3. Grant of Patent License. Subject to the terms and conditions of this License, each Contributor hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable patent license to make, have made, use, offer to sell, sell, import, and otherwise transfer the Work.

4. Redistribution. You may reproduce and distribute copies of the Work or Derivative Works thereof in any medium, with or without modifications, and in Source or Object form, provided that You meet the following conditions:

a) You must give any other recipients of the Work or Derivative Works a copy of this License; and

b) You must cause any modified files to carry prominent notices stating that You changed the files; and

c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work; and

d) If the Work includes a "NOTICE" text file as part of its distribution, then any Derivative Works that You distribute must include a readable copy of the attribution notices contained within such NOTICE file.
    """,

    "GNU General Public License v3.0 (GPL-3.0)": """
GNU GENERAL PUBLIC LICENSE
Version 3, 29 June 2007

Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
Everyone is permitted to copy and distribute verbatim copies of this license document, but changing it is not allowed.

Preamble
The GNU General Public License is a free, copyleft license for software and other kinds of works.

The licenses for most software and other practical works are designed to take away your freedom to share and change the works. By contrast, the GNU General Public License is intended to guarantee your freedom to share and change all versions of a program--to make sure it remains free software for all its users.

1. Source Code.
The "source code" for a work means the preferred form of the work for making modifications to it. "Object code" means any non-source form of a work.

2. Basic Permissions.
All rights granted under this License are granted for the term of copyright on the Program, and are irrevocable provided the stated conditions are met.

3. Protecting Users' Legal Rights From Anti-Circumvention Law.
No covered work shall be deemed part of an effective technological measure under any applicable law fulfilling obligations under article 11 of the WIPO copyright treaty adopted on 20 December 1996.

4. Conveying Verbatim Copies.
You may convey verbatim copies of the Program's source code as you receive it, in any medium, provided that you conspicuously and appropriately publish on each copy an appropriate copyright notice.

5. Conveying Modified Source Versions.
You may convey a work based on the Program, or the modifications to produce it from the Program, in the form of source code under the terms of section 4, provided that you also meet all of these conditions:

a) The work must carry prominent notices stating that you modified it, and giving a relevant date.
b) The work must carry prominent notices stating that it is released under this License and any conditions added under section 7.
c) You must license the entire work, as a whole, under this License to anyone who comes into possession of a copy.
    """,

    "GNU General Public License v2.0 (GPL-2.0)": """
GNU GENERAL PUBLIC LICENSE
Version 2, June 1991

Copyright (C) 1989, 1991 Free Software Foundation, Inc.
51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA
Everyone is permitted to copy and distribute verbatim copies of this license document, but changing it is not allowed.

Preamble
The licenses for most software are designed to take away your freedom to share and change it. By contrast, the GNU General Public License is intended to guarantee your freedom to share and change free software--to make sure the software is free for all its users.

1. You may copy and distribute verbatim copies of the Program's source code as you receive it, in any medium, provided that you conspicuously and appropriately publish on each copy an appropriate copyright notice and disclaimer of warranty.

2. You may modify your copy or copies of the Program or any portion of it, thus forming a work based on the Program, and copy and distribute such modifications or work under the terms of Section 1 above, provided that you also meet all of these conditions:

a) You must cause the modified files to carry prominent notices stating that you changed the files and the date of any change.
b) You must cause any work that you distribute or publish, that in whole or in part contains or is derived from the Program or any part thereof, to be licensed as a whole at no charge to all third parties under the terms of this License.

3. You may copy and distribute the Program (or a work based on it, under Section 2) in object code or executable form under the terms of Sections 1 and 2 above provided that you also do one of the following:

a) Accompany it with the complete corresponding machine-readable source code.
b) Accompany it with a written offer, valid for at least three years, to give any third party, for a charge no more than your cost of physically performing source distribution.
    """,

    "GNU Lesser General Public License v3.0 (LGPL-3.0)": """
GNU LESSER GENERAL PUBLIC LICENSE
Version 3, 29 June 2007

Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
Everyone is permitted to copy and distribute verbatim copies of this license document, but changing it is not allowed.

This version of the GNU Lesser General Public License incorporates the terms and conditions of version 3 of the GNU General Public License, supplemented by the additional permissions listed below.

1. Application of This License.
This License applies to any specially marked work whose copyright holder states that it is governed by the GNU Lesser General Public License (also referred to as "this License").

2. Giving Credit.
You may conspicuously and appropriately publish on each copy an appropriate copyright notice and disclaimer of warranty, keep intact all the notices that refer to this License and to the absence of any warranty, and give any other recipients of the Program a copy of this License along with the Program.

3. Combining Works.
You may convey a Combined Work under terms of your choice that, taken together, effectively do not restrict modification of the portions of the Library contained in the Combined Work and reverse engineering for debugging such modifications.
    """,

    "GNU Affero General Public License v3.0 (AGPL-3.0)": """
GNU AFFERO GENERAL PUBLIC LICENSE
Version 3, 19 November 2007

Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
Everyone is permitted to copy and distribute verbatim copies of this license document, but changing it is not allowed.

Preamble
The GNU Affero General Public License is a free, copyleft license for software and other kinds of works, specifically designed to ensure cooperation with the community in the case of network server software.

1. Source Code.
The "source code" for a work means the preferred form of the work for making modifications to it.

2. Network Use Is Distribution.
If you modify a covered work such that your modified version is made available to users through a computer network, this constitutes conveying the work under this License.

3. Remote Network Interaction.
Notwithstanding any other provision of this License, if you modify the Program, your modified version must prominently offer all users interacting with it remotely through a computer network an opportunity to receive the Corresponding Source of your version.
    """,

    "BSD 2-Clause License (Simplified)": """
BSD 2-Clause License

Copyright (c) [year], [copyright holder]
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
    """,

    "BSD 3-Clause License (New)": """
BSD 3-Clause License

Copyright (c) [year], [copyright holder]
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
    """,

    "Mozilla Public License 2.0 (MPL-2.0)": """
Mozilla Public License Version 2.0
==================================

1. Definitions
--------------

1.1. "Contributor" means each individual or legal entity that creates or contributes to the creation of Modifications.

1.2. "Contributor Version" means the combination of the Original Code, prior Modifications used by a Contributor, and the Modifications made by that particular Contributor.

1.3. "Covered Software" means Source Code Form to which the initial Contributor has attached the notice in Exhibit A.

1.4. "Incompatible With Secondary Licenses" means that the initial Contributor has marked the file as being subject to the "Incompatible With Secondary Licenses" notice.

1.5. "Licensable" means having the right to grant, to the maximum extent possible, whether at the time of the initial grant or subsequently, any and all of the rights conveyed by this License.

2. Source Code License
---------------------

Subject to the terms of this License, each Contributor hereby grants You a world-wide, royalty-free, non-exclusive license to use, reproduce, modify, display, perform, sublicense and distribute the Source Code Form.

3. Distribution of a Covered Software
------------------------------------

3.1. Distribution of Source Form
All distribution of Covered Software in Source Code Form, including any Modifications that You create or to which You contribute, must be under the terms of this License.

3.2. Distribution of Executable Form
If You distribute Covered Software in Executable Form then:

a) such Covered Software must also be made available in Source Code Form; and
b) You must inform recipients of the Executable Form how to obtain a copy of such Source Code Form by reasonable means.
    """,

    "Eclipse Public License 2.0 (EPL-2.0)": """
Eclipse Public License - v 2.0

THE ACCOMPANYING PROGRAM IS PROVIDED UNDER THE TERMS OF THIS ECLIPSE PUBLIC LICENSE ("AGREEMENT"). ANY USE, REPRODUCTION OR DISTRIBUTION OF THE PROGRAM CONSTITUTES RECIPIENT'S ACCEPTANCE OF THIS AGREEMENT.

1. DEFINITIONS

"Contribution" means:
a) in the case of the initial Contributor, the initial content Distributed under this Agreement, and
b) in the case of each subsequent Contributor:
i) changes to the Program, and
ii) additions to the Program;

where such changes and/or additions to the Program originate from and are Distributed by that particular Contributor.

2. GRANT OF RIGHTS

Subject to the terms of this Agreement, each Contributor hereby grants Recipient a non-exclusive, worldwide, royalty-free copyright license to reproduce, prepare derivative works of, publicly display, publicly perform, distribute and sublicense the Contribution of such Contributor, if any, and such derivative works, in source code and object code form.

3. REQUIREMENTS

A Contributor may choose to Distribute the Program under a license different than this Agreement, provided that such license:
a) effectively disclaims on behalf of all Contributors all warranties and conditions, express and implied, including warranties or conditions of title and non-infringement, and implied warranties or conditions of merchantability and fitness for a particular purpose;
b) effectively excludes on behalf of all Contributors all liability for damages, including direct, indirect, special, incidental and consequential damages, such as lost profits.
    """,

    "Unlicense": """
This is free and unencumbered software released into the public domain.

Anyone is free to copy, modify, publish, use, compile, sell, or distribute this software, either in source code form or as a compiled binary, for any purpose, commercial or non-commercial, and by any means.

In jurisdictions that recognize copyright laws, the author or authors of this software dedicate any and all copyright interest in the software to the public domain. We make this dedication for the benefit of the public at large and to the detriment of our heirs and successors. We intend this dedication to be an overt act of relinquishment in perpetuity of all present and future rights to this software under copyright law.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
    """,

    "Creative Commons Zero v1.0 Universal (CC0-1.0)": """
Creative Commons Legal Code

CC0 1.0 Universal

CREATIVE COMMONS CORPORATION IS NOT A LAW FIRM AND DOES NOT PROVIDE LEGAL SERVICES. DISTRIBUTION OF THIS DOCUMENT DOES NOT CREATE AN ATTORNEY-CLIENT RELATIONSHIP. CREATIVE COMMONS PROVIDES THIS INFORMATION ON AN "AS-IS" BASIS. CREATIVE COMMONS MAKES NO WARRANTIES REGARDING THE USE OF THIS DOCUMENT OR THE INFORMATION OR WORKS PROVIDED HEREUNDER, AND DISCLAIMS LIABILITY FOR DAMAGES RESULTING FROM THE USE OF THIS DOCUMENT OR THE INFORMATION OR WORKS PROVIDED HEREUNDER.

Statement of Purpose

The laws of most jurisdictions throughout the world automatically confer exclusive Copyright and Related Rights upon the creator and subsequent owners of an original work of authorship and/or a database.

Affirmation

I hereby affirm, represent and warrant, to the best of my knowledge and belief that:

1. The Copyright and Related Rights in the Work I have identified are, to the best of my knowledge, entirely owned by me or by my employer, and no third party has any right, claim or interest in or to the Copyright and Related Rights in the Work.

2. The Work does not, to the best of my knowledge, infringe the Copyright and Related Rights of any third party.

Copyright Waiver

To the greatest extent permitted by, but not in contravention of, applicable law, I hereby fully, faithfully, and permanently waive, abandon, and surrender my Copyright and Related Rights in the Work.
    """,

    "ISC License": """
ISC License

Copyright (c) [year], [copyright holder]

Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
    """,

    "Zlib License": """
zlib License

Copyright (c) [year] [copyright holder]

This software is provided 'as-is', without any express or implied warranty. In no event will the authors be held liable for any damages arising from the use of this software.

Permission is granted to anyone to use this software for any purpose, including commercial applications, and to alter it and redistribute it freely, subject to the following restrictions:

1. The origin of this software must not be misrepresented; you must not claim that you wrote the original software. If you use this software in a product, an acknowledgment in the product documentation would be appreciated but is not required.

2. Altered source versions must be plainly marked as such, and must not be misrepresented as being the original software.

3. This notice may not be removed or altered from any source distribution.
    """,

    "Boost Software License 1.0": """
Boost Software License - Version 1.0 - August 17th, 2003

Permission is hereby granted, free of charge, to any person or organization obtaining a copy of the software and accompanying documentation covered by this license (the "Software") to use, reproduce, display, distribute, execute, and transmit the Software, and to prepare derivative works of the Software, and to permit third-parties to whom the Software is furnished to do so, all subject to the following:

The copyright notices in the Software and this entire statement, including the above license grant, this restriction and the following disclaimer, must be included in all copies of the Software, in whole or in part, and all derivative works of the Software, unless such copies or derivative works are solely in the form of machine-executable object code generated by a source language processor.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, TITLE AND NON-INFRINGEMENT. IN NO EVENT SHALL THE COPYRIGHT HOLDERS OR ANYONE DISTRIBUTING THE SOFTWARE BE LIABLE FOR ANY DAMAGES OR OTHER LIABILITY, WHETHER IN CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
    """,

    "Microsoft Public License (Ms-PL)": """
Microsoft Public License (Ms-PL)

This license governs use of the accompanying software. If you use the software, you accept this license. If you do not accept the license, do not use the software.

1. Definitions

The terms "reproduce," "reproduction," "derivative works," and "distribution" have the same meaning here as under U.S. copyright law. A "contribution" is the original software, or any additions or changes to the software. A "contributor" is any person that distributes its contribution under this license.

2. Grant of Rights

Subject to the terms of this license, each contributor grants you a non-exclusive, worldwide, royalty-free copyright license to reproduce its contribution, prepare derivative works of its contribution, and distribute its contribution or any derivative works that you create.

3. Conditions and Limitations

(A) No Trademark License- This license does not grant you rights to use any contributors' name, logo, or trademarks.
(B) If you bring a patent claim against any contributor over patents that you claim are infringed by the software, your patent license from such contributor to the software ends automatically.
(C) If you distribute any portion of the software, you must retain all copyright, patent, trademark, and attribution notices that are present in the software.
(D) If you distribute any portion of the software in source code form, you may do so only under this license by including a complete copy of this license with your distribution.
    """,

    "University of Illinois/NCSA Open Source License": """
University of Illinois/NCSA Open Source License

Copyright (c) [year] [copyright holder]
All rights reserved.

Developed by: [institution/developer]
              [department]
              [url]

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal with the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

* Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimers.
* Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimers in the documentation and/or other materials provided with the distribution.
* Neither the names of [copyright holder], [institution/developer], nor the names of its contributors may be used to endorse or promote products derived from this Software without specific prior written permission.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE CONTRIBUTORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS WITH THE SOFTWARE.
    """,

    "Artistic License 2.0": """
Artistic License 2.0

Copyright (c) [year] [copyright holder]

Everyone is permitted to copy and distribute verbatim copies of this license document, but changing it is not allowed.

Preamble

This license establishes the terms under which a given free software Package may be copied, modified, distributed, and/or redistributed. The intent is that the Copyright Holder maintains some artistic control over the development of that Package while still keeping the Package available as open source and free software.

You are always permitted to make arrangements wholly outside of this license directly with the Copyright Holder of a given Package. If the terms of this license do not permit the full use that you propose to make of the Package, you should contact the Copyright Holder and seek a different licensing arrangement.

1. Permissions

a) Use
You may use the Package for any purpose, personal, business, research, or otherwise.

b) Copy
You may copy the Package into any number of machines or systems, and may make any number of copies for archival or backup purposes.

c) Distribute
You may distribute verbatim copies of any material in the Package.
    """,

    "Do What The F*ck You Want To Public License (WTFPL)": """
DO WHAT THE FUCK YOU WANT TO PUBLIC LICENSE
Version 2, December 2004

Copyright (C) 2004 Sam Hocevar <sam@hocevar.net>

Everyone is permitted to copy and distribute verbatim or modified copies of this license document, and changing it is allowed as long as the name is changed.

DO WHAT THE FUCK YOU WANT TO PUBLIC LICENSE
TERMS AND CONDITIONS FOR COPYING, DISTRIBUTION AND MODIFICATION

0. You just DO WHAT THE FUCK YOU WANT TO.
    """,

    "PostgreSQL License": """
PostgreSQL Database Management System
(formerly known as Postgres, then as Postgres95)

Portions Copyright (c) 1996-2023, PostgreSQL Global Development Group

Portions Copyright (c) 1994, The Regents of the University of California

Permission to use, copy, modify, and distribute this software and its documentation for any purpose, without fee, and without a written agreement is hereby granted, provided that the above copyright notice and this paragraph and the following two paragraphs appear in all copies.

IN NO EVENT SHALL THE UNIVERSITY OF CALIFORNIA BE LIABLE TO ANY PARTY FOR DIRECT, INDIRECT, SPECIAL, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, INCLUDING LOST PROFITS, ARISING OUT OF THE USE OF THIS SOFTWARE AND ITS DOCUMENTATION, EVEN IF THE UNIVERSITY OF CALIFORNIA HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

THE UNIVERSITY OF CALIFORNIA SPECIFICALLY DISCLAIMS ANY WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE. THE SOFTWARE PROVIDED HEREUNDER IS ON AN "AS IS" BASIS, AND THE UNIVERSITY OF CALIFORNIA HAS NO OBLIGATIONS TO PROVIDE MAINTENANCE, SUPPORT, UPDATES, ENHANCEMENTS, OR MODIFICATIONS.
    """
}

ADDITIONAL_LICENSES = [
    ("GNU Free Documentation License v1.3 (GFDL-1.3)", "GNU FREE DOCUMENTATION LICENSE"),
    ("Eclipse Public License 1.0 (EPL-1.0)", "Eclipse Public License - v 1.0"),
    ("Common Public License 1.0 (CPL-1.0)", "Common Public License Version 1.0"),
    ("Common Development and Distribution License 1.0 (CDDL-1.0)", "COMMON DEVELOPMENT AND DISTRIBUTION LICENSE (CDDL)"),
    ("Academic Free License v3.0 (AFL-3.0)", "Academic Free License"),
    ("Open Software License 3.0 (OSL-3.0)", "Open Software License"),
    ("CeCILL Free Software License Agreement v2.1", "CECILL FREE SOFTWARE LICENSE AGREEMENT"),
    ("European Union Public License 1.2 (EUPL-1.2)", "EUROPEAN UNION PUBLIC LICENCE"),
    ("Creative Commons Attribution 4.0 International (CC-BY-4.0)", "Creative Commons Attribution 4.0 International"),
    ("Creative Commons Attribution-ShareAlike 4.0 International (CC-BY-SA-4.0)", "Creative Commons Attribution-ShareAlike 4.0 International"),
    ("SIL Open Font License 1.1 (OFL-1.1)", "SIL OPEN FONT LICENSE Version 1.1"),
    ("HPND License", "Permission to use, copy, modify, and distribute this software and its documentation"),
    ("BSD 4-Clause License (Original)", "Copyright (c) [year], [copyright holder] All rights reserved"),
    ("JSON License", "The Software shall be used for Good, not Evil"),
    ("PHP License v3.01", "PHP License"),
    ("Perl License (Artistic+GPL)", "This program is free software; you can redistribute it and/or modify it under the terms of either: the GNU General Public License as published by the Free Software Foundation; or the Artistic License"),
    ("Python Software Foundation License 2.0", "PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2"),
    ("Ruby License", "Ruby is copyrighted free software by Yukihiro Matsumoto"),
    ("Java(tm) Cryptography Extension", "Copyright (c) 1997, 2017, Oracle and/or its affiliates. All rights reserved"),
    ("X11 License", "Copyright (c) [year] [copyright holder] Permission is hereby granted, free of charge"),
    ("MIT No Attribution (MIT-0)", "MIT No Attribution Copyright [year] [copyright holder]"),
    ("BSD Zero Clause License (0BSD)", "Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted"),
    ("University of Washington FreeBSD License", "Copyright (c) [year], [copyright holder] All rights reserved"),
    ("ISC License (Internet Systems Consortium)", "Internet Systems Consortium license"),
    ("Netscape Public License (NPL)", "NETSCAPE PUBLIC LICENSE"),
    ("Mozilla Public License 1.1 (MPL-1.1)", "Mozilla Public License Version 1.1"),
    (" Affero General Public License v1.0 (AGPL-1.0)", "AFFERO GENERAL PUBLIC LICENSE"),
    ("GNU Library General Public License v2.0 (LGPL-2.0)", "GNU LIBRARY GENERAL PUBLIC LICENSE"),
    ("Lesser General Public License v2.1 (LGPL-2.1)", "GNU LESSER GENERAL PUBLIC LICENSE"),
    ("Q Public License (QPL-1.0)", "Q PUBLIC LICENSE"),
    ("Sleepycat License", "Sleepycat License"),
    ("Zope Public License 2.1 (ZPL-2.1)", "ZOPE PUBLIC LICENSE"),
    ("Apache License 1.1", "Apache License Version 1.1"),
    ("Apache License 1.0", "Apache License 1.0"),
    ("OpenSSL License", "OpenSSL License"),
    ("SSLeay License", "SSLeay License"),
    ("Four-Dimensionalism License", "Four-Dimensionalism License"),
    ("Creative Commons Zero v1.0 Universal", "CREATIVE COMMONS CC0 1.0 UNIVERSAL"),
    ("Do No Harm License", "Do No Harm License"),
    ("Anti-996 License 1.0", "Anti 996 License"),
    ("Hippocratic License 3.0", "HIPPOCRATIC LICENSE"),
    ("Mumbo Jumbo License", "MUMBO JUMBO LICENSE"),
    ("PDDL (Public Domain Dedication and License)", "PUBLIC DOMAIN DEDICATION AND LICENSE"),
    ("ODC Attribution (ODC-BY)", "OPEN DATA COMMONS ATTRIBUTION LICENSE"),
    ("ODC Open Database License (ODbL)", "OPEN DATA COMMONS OPEN DATABASE LICENSE"),
    ("Non-Profit Open Software License 3.0 (NPOSL-3.0)", "NON-PROFIT OPEN SOFTWARE LICENSE 3.0"),
    ("BitTorrent Open Source License", "BITTORRENT OPEN SOURCE LICENSE"),
    ("The Unlicense", "This is free and unencumbered software released into the public domain"),
    ("Creative Commons Public Domain Mark 1.0", "PUBLIC DOMAIN MARK 1.0"),
    ("NASA Open Source Agreement v1.3 (NASA-1.3)", "NASA OPEN SOURCE AGREEMENT"),
    ("Department of Energy Public License (DOE-PL)", "DEPARTMENT OF ENERGY PUBLIC LICENSE"),
    ("NASA Public License (NASA-PL)", "NASA PUBLIC LICENSE"),
    ("LaTeX Project Public License 1.3c (LPPL-1.3c)", "LATEX PROJECT PUBLIC LICENSE"),
    ("Creative Commons Attribution-NonCommercial 4.0 (CC-BY-NC-4.0)", "Creative Commons Attribution-NonCommercial 4.0 International"),
    ("Creative Commons Attribution-NoDerivatives 4.0 (CC-BY-ND-4.0)", "Creative Commons Attribution-NoDerivatives 4.0 International"),
    ("GNU General Public License v1.0 (GPL-1.0)", "GNU GENERAL PUBLIC LICENSE Version 1"),
    ("Affero General Public License v2.0 (AGPL-2.0)", "Affero General Public License"),
    ("Mozilla Public License 1.0 (MPL-1.0)", "Mozilla Public License Version 1.0"),
    ("Common Public Attribution License 1.0 (CPAL-1.0)", "COMMON PUBLIC ATTRIBUTION LICENSE"),
    ("Reciprocal Public License 1.5 (RPL-1.5)", "RECIPROCAL PUBLIC LICENSE"),
    ("RealNetworks Public Source License (RPSL)", "REALNETWORKS PUBLIC SOURCE LICENSE"),
    ("Sun Public License (SPL)", "SUN PUBLIC LICENSE"),
    ("IBM Public License 1.0 (IPL-1.0)", "IBM PUBLIC LICENSE"),
    ("Sybase Open Source License", "SYBASE OPEN SOURCE LICENSE"),
    ("Jabber Open Source License", "JABBER OPEN SOURCE LICENSE"),
    ("Intel Open Source License", "INTEL OPEN SOURCE LICENSE"),
    ("Zend Framework License", "ZEND FRAMEWORK LICENSE"),
    ("PHP License v3.0", "PHP LICENSE VERSION 3.0"),
    ("CNRI Python License", "CNRI LICENSE AGREEMENT FOR PYTHON"),
    ("Historical Permission Notice and Disclaimer (HPND)", "HISTORICAL PERMISSION NOTICE AND DISCLAIMER"),
    ("MIT +no-false-attribs License", "MIT +no-false-attribs License"),
    ("SGI Free Software License B (SGI-B-2.0)", "SGI FREE SOFTWARE LICENSE B"),
    ("Lucent Public License 1.02 (LPL-1.02)", "LUCENT PUBLIC LICENSE"),
    ("Microsoft Reciprocal License (Ms-RL)", "Microsoft Reciprocal License"),
    ("Microsoft Limited Public License (Ms-LPL)", "Microsoft Limited Public License"),
    ("Eiffel Forum License v2", "Eiffel Forum License"),
    ("Nethack General Public License (NGPL)", "NETHACK GENERAL PUBLIC LICENSE"),
    ("Educational Community License 2.0 (ECL-2.0)", "EDUCATIONAL COMMUNITY LICENSE"),
    ("Vim License", "VIM LICENSE"),
    ("Boost Software License 1.0", "BOOST SOFTWARE LICENSE"),
    ("wxWindows Library License", "wxWINDOWS LIBRARY LICENSE"),
    ("XFree86 License 1.1", "XFree86 1.1 License"),
    ("X Consortium License", "X CONSORTIUM LICENSE"),
    ("Public Domain", "PUBLIC DOMAIN"),
    ("CC0 (Creative Commons Zero)", "CC0 1.0 UNIVERSAL"),
    ("Free Public License 1.0.0", "FREE PUBLIC LICENSE"),
    ("Mulan Permissive Software License v2 (MulanPSL-2.0)", "Mulan Permissive Software License"),
    ("Mulan Open Source License v1 (MulanOSL-1.0)", "Mulan Open Source License"),
    ("Commercial/Proprietary License", "Proprietary and Confidential. All rights reserved."),
    ("Commercial Software License Agreement", "COMMERCIAL SOFTWARE LICENSE AGREEMENT"),
    ("Closed Source License", "This software is proprietary and confidential. Unauthorized copying is strictly prohibited."),
]

for name, sample_text in ADDITIONAL_LICENSES:
    if name not in OPEN_SOURCE_LICENSES:
        OPEN_SOURCE_LICENSES[name] = sample_text


class _LicenseVectorSearchMeta(type):
    _instances = {}
    _instance_lock = threading.Lock()
    
    def __call__(cls, *args, **kwargs):
        model_name = kwargs.get('model_name', 'all-MiniLM-L6-v2')
        cache_file = kwargs.get('cache_file', 'license_vectors.pkl')
        
        key = (cls, model_name, cache_file)
        
        with cls._instance_lock:
            if key not in cls._instances:
                instance = super().__call__(*args, **kwargs)
                cls._instances[key] = instance
            return cls._instances[key]


class LicenseVectorSearch(metaclass=_LicenseVectorSearchMeta):
    _init_lock = threading.RLock()
    _build_lock = threading.Lock()
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2', cache_file: str = 'license_vectors.pkl'):
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self.model_name = model_name
        self.cache_file = cache_file
        self.model = None
        self.license_names = []
        self.license_vectors = None
        self._model_loading = False
        self._vectors_loaded = False
        self._building_vectors = False
        self._initialized = False
        self._lock_file = f"{cache_file}.lock"
    
    def _get_cache_hash(self) -> str:
        content = "|".join(sorted(OPEN_SOURCE_LICENSES.keys())) + f"|{self.model_name}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def _acquire_file_lock(self, lock_fd, exclusive: bool = True):
        lock_type = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        try:
            fcntl.flock(lock_fd, lock_type | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False
    
    def _release_file_lock(self, lock_fd):
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        except Exception:
            pass
    
    def _load_model(self):
        if self.model is not None:
            return
        
        with self._init_lock:
            if self.model is not None:
                return
            
            if self._model_loading:
                while self._model_loading:
                    threading.Event().wait(0.1)
                return
            
            self._model_loading = True
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(self.model_name)
            finally:
                self._model_loading = False
    
    def _load_cached_vectors(self) -> bool:
        if not os.path.exists(self.cache_file):
            return False
        
        lock_fd = None
        try:
            lock_fd = os.open(self._lock_file, os.O_RDONLY | os.O_CREAT, 0o644)
            if not self._acquire_file_lock(lock_fd, exclusive=False):
                return False
            
            try:
                with open(self.cache_file, 'rb') as f:
                    data = pickle.load(f)
                    
                    expected_hash = self._get_cache_hash()
                    if data.get('hash') != expected_hash:
                        print("Cache hash mismatch, rebuilding...")
                        return False
                    
                    self.license_names = data['names']
                    self.license_vectors = data['vectors']
                    self._vectors_loaded = True
                    print(f"Loaded {len(self.license_names)} license vectors from cache")
                    return True
            except (pickle.UnpicklingError, KeyError, EOFError):
                print("Corrupted cache file, rebuilding...")
                return False
        except Exception as e:
            print(f"Error loading cache: {e}")
            return False
        finally:
            if lock_fd is not None:
                self._release_file_lock(lock_fd)
                os.close(lock_fd)
        
        return False
    
    def _build_vectors(self):
        if self._vectors_loaded:
            return
        
        with self._build_lock:
            if self._vectors_loaded:
                return
            
            if self._building_vectors:
                while self._building_vectors:
                    threading.Event().wait(0.1)
                return
            
            self._building_vectors = True
            try:
                if self._load_cached_vectors():
                    return
                
                print("Building license vector database...")
                self._load_model()
                
                self.license_names = list(OPEN_SOURCE_LICENSES.keys())
                texts = [OPEN_SOURCE_LICENSES[name] for name in self.license_names]
                
                self.license_vectors = self.model.encode(texts, show_progress_bar=False)
                
                cache_data = {
                    'names': self.license_names,
                    'vectors': self.license_vectors,
                    'hash': self._get_cache_hash(),
                    'model_name': self.model_name,
                    'license_count': len(self.license_names)
                }
                
                lock_fd = None
                try:
                    lock_fd = os.open(self._lock_file, os.O_WRONLY | os.O_CREAT, 0o644)
                    if self._acquire_file_lock(lock_fd, exclusive=True):
                        try:
                            with open(self.cache_file, 'wb') as f:
                                pickle.dump(cache_data, f)
                            print(f"Cached {len(self.license_names)} license vectors")
                        finally:
                            self._release_file_lock(lock_fd)
                except Exception as e:
                    print(f"Warning: Could not cache vectors: {e}")
                finally:
                    if lock_fd is not None:
                        os.close(lock_fd)
                
                self._vectors_loaded = True
                
            finally:
                self._building_vectors = False
    
    def _load_or_build_vectors(self):
        if not self._vectors_loaded:
            self._build_vectors()
    
    def is_initialized(self) -> bool:
        return self._vectors_loaded and self.model is not None
    
    def initialize(self, force_rebuild: bool = False):
        if force_rebuild:
            self._vectors_loaded = False
            if os.path.exists(self.cache_file):
                try:
                    os.remove(self.cache_file)
                except Exception:
                    pass
        
        self._load_model()
        self._load_or_build_vectors()
        self._initialized = True
    
    def _ensure_initialized(self):
        if not self.is_initialized():
            self.initialize()
    
    def search(self, text: str, top_k: int = 5) -> List[Dict]:
        self._ensure_initialized()
        
        text_vector = self.model.encode([text])[0]
        
        similarities = cosine_similarity([text_vector], self.license_vectors)[0]
        
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append({
                'license_name': self.license_names[idx],
                'similarity': float(similarities[idx]),
                'confidence': 'High' if similarities[idx] > 0.8 else 'Medium' if similarities[idx] > 0.6 else 'Low'
            })
        
        return results
    
    def identify_license(self, text: str, threshold: float = 0.65) -> Optional[Dict]:
        results = self.search(text, top_k=3)
        
        if results and results[0]['similarity'] >= threshold:
            return results[0]
        return None
    
    def batch_identify(self, texts: List[str], threshold: float = 0.65) -> List[Optional[Dict]]:
        self._ensure_initialized()
        
        text_vectors = self.model.encode(texts)
        
        similarities = cosine_similarity(text_vectors, self.license_vectors)
        
        results = []
        for sims in similarities:
            top_idx = np.argmax(sims)
            if sims[top_idx] >= threshold:
                results.append({
                    'license_name': self.license_names[top_idx],
                    'similarity': float(sims[top_idx]),
                    'confidence': 'High' if sims[top_idx] > 0.8 else 'Medium' if sims[top_idx] > 0.6 else 'Low'
                })
            else:
                results.append(None)
        
        return results
    
    def reset(self):
        with self._init_lock:
            self.model = None
            self.license_names = []
            self.license_vectors = None
            self._vectors_loaded = False
            self._initialized = False
    
    @classmethod
    def clear_instance_cache(cls):
        with cls._instance_lock:
            cls._instances.clear()


def get_license_category(license_name: str) -> str:
    name_lower = license_name.lower()
    
    if any(keyword in name_lower for keyword in ['gpl', 'agpl', 'affero']):
        return 'Copyleft (Strong)'
    elif any(keyword in name_lower for keyword in ['lgpl', 'mpl', 'epl', 'cddl']):
        return 'Copyleft (Weak/Limited)'
    elif any(keyword in name_lower for keyword in ['mit', 'apache', 'bsd', 'isc', 'zlib', 'boost', 'unlicense', 'cc0', 'wtfpl']):
        return 'Permissive'
    elif any(keyword in name_lower for keyword in ['commercial', 'proprietary', 'closed']):
        return 'Commercial/Proprietary'
    elif any(keyword in name_lower for keyword in ['cc-by', 'creative commons', 'ofl']):
        return 'Creative Commons / Content'
    else:
        return 'Other'


if __name__ == '__main__':
    searcher = LicenseVectorSearch()
    searcher.initialize()
    
    test_texts = [
        "Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files.",
        "GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007",
        "Licensed under the Apache License, Version 2.0",
    ]
    
    for text in test_texts:
        result = searcher.identify_license(text)
        if result:
            print(f"Text: '{text[:50]}...'")
            print(f"  Match: {result['license_name']} ({result['similarity']:.2f}, {result['confidence']})")
        else:
            print(f"Text: '{text[:50]}...' - No match found")
