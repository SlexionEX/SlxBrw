# -*- coding: utf-8 -*-
"""Generate the three product detail pages from the CyberCheese template head."""
import io, os

BASE = os.path.dirname(os.path.abspath(__file__))
head = io.open(os.path.join(BASE, '_template_head.txt'), encoding='utf-8').read()

FOOT = '''    <a class="back" href="/products"><i class="fa-solid fa-arrow-left"></i><span data-en="Back to products">返回产品中心</span></a>
</div>
<script src="/navbar.js?v=20261127.1"></script>
<script src="/i18n.js"></script>
<script src="/account.js?v=20260925.1"></script>
</body>
</html>
'''


def dl(href, icon, title_zh, title_en, sub):
    return '''            <a href="%s">
                <i class="%s"></i>
                <span>
                    <span class="t" data-en="%s">%s</span>
                    <span class="s">%s</span>
                </span>
            </a>''' % (href, icon, title_en, title_zh, sub)


def page(meta_desc, keywords, title, hero_title, hero_sub, hero_body, chips,
         downloads, note, features, controls, requirements, faq):
    # swap the template's title/description/keywords
    h = head.replace('赛博奶酪 CyberCheese — 1 只猫 vs 4 只老鼠的 3D 非对称追逃游戏。Windows / macOS / Linux 免费下载，支持联机，也可直接在浏览器里玩。', meta_desc)
    h = h.replace('CyberCheese,赛博奶酪,非对称竞技,追逃游戏,联机游戏,Windows,macOS,Linux,WebGL', keywords)
    h = h.replace('赛博奶酪 CyberCheese | Slexion', title)

    parts = [h, '<body>\n<div class="blobs"></div>\n<div class="container">\n']
    parts.append('    <h1 class="glitch">%s</h1>\n' % hero_title)
    parts.append('    <p class="glitch-sub" data-en="%s">%s</p>\n\n' % (hero_sub[1], hero_sub[0]))

    parts.append('    <div class="card hero">\n        <h2 data-en="About">关于这款游戏</h2>\n')
    parts.append(hero_body)
    parts.append('        <div class="meta">\n')
    for c in chips:
        parts.append('            <span class="chip"%s>%s</span>\n' %
                     ((' data-en="%s"' % c[1]) if c[1] else '', c[0]))
    parts.append('        </div>\n    </div>\n\n')

    parts.append('    <div class="card">\n        <h2 data-en="Download">下载</h2>\n        <div class="dl">\n')
    parts.append('\n'.join(downloads))
    parts.append('\n        </div>\n        <div class="note">\n')
    parts.append(note)
    parts.append('\n        </div>\n    </div>\n\n')

    parts.append('    <div class="card">\n        <h2 data-en="Features">玩法要点</h2>\n        <ul>\n')
    for zh, en in features:
        parts.append('            <li data-en="%s">%s</li>\n' % (en, zh))
    parts.append('        </ul>\n    </div>\n\n')

    if controls:
        parts.append('    <div class="card">\n        <h2 data-en="Controls">操作</h2>\n        <table>\n')
        parts.append('            <tr><th data-en="Key">按键</th><th data-en="Action">作用</th></tr>\n')
        for keys, zh, en in controls:
            parts.append('            <tr><td>%s</td><td data-en="%s">%s</td></tr>\n' % (keys, en, zh))
        parts.append('        </table>\n    </div>\n\n')

    parts.append('    <div class="card">\n        <h2 data-en="System requirements">系统要求</h2>\n        <table>\n')
    parts.append('            <tr><th data-en="Item">项目</th><th data-en="Requirement">要求</th></tr>\n')
    for item, en_item, val, en_val in requirements:
        parts.append('            <tr><td data-en="%s">%s</td><td data-en="%s">%s</td></tr>\n' %
                     (en_item, item, en_val, val))
    parts.append('        </table>\n    </div>\n\n')

    parts.append('    <div class="card">\n        <h2 data-en="FAQ">常见问题</h2>\n        <ul>\n')
    for qzh, qen, az, ae in faq:
        parts.append('            <li><strong data-en="%s">%s</strong> —— <span data-en="%s">%s</span></li>\n' %
                     (qen, qzh, ae, az))
    parts.append('        </ul>\n    </div>\n\n')
    parts.append(FOOT)
    return ''.join(parts)


# ---------------- AirFight ----------------
airfight = page(
    'AirFight 空战飞行游戏 — 二战题材模块化损伤 dogfight，真实气动与机场起降。Windows / macOS / Linux 免费下载。',
    'AirFight,空战,飞行游戏,狗斗,模块化损伤,Windows,macOS,Linux',
    'AirFight 空战 | Slexion',
    'AIRFIGHT',
    ('二战空战飞行 · 模块化损伤 · 真实气动', 'WWII dogfight · modular damage · real aerodynamics'),
    '''        <p data-en="AirFight is a WWII dogfight flight game built around a real flight model and modular damage. Take off from the runway, climb on aerodynamics, mix it up with bandits, and come back for an approach and landing — there is no global health bar: a round hits the exact part it strikes.">
            一款二战题材的空战飞行游戏，核心是真实飞行模型与模块化损伤。从跑道滑跑起飞、按气动规律爬升、与敌机空中缠斗，再回到机场进近接地——没有全局血条，子弹打中哪个部件，就只有那个部件受损。
        </p>
        <p style="margin-top:12px" data-en="Two airframes, AB (arcade) and RB (realistic) modes, airfield operations and AA defences.">
            两架经典战机、AB（街机）与 RB（拟真）两种模式，外加完整的机场起降流程与防空火力。
        </p>''',
    [('v1.0', ''), ('Windows / macOS / Linux', 'Windows / macOS / Linux'), ('单机', 'Single player'), ('免费', 'Free')],
    [
        dl('https://dl-setup.slexion.com/airfight/AirFightInstaller.exe', 'fa-solid fa-download',
           'Windows 安装版（推荐）', 'Windows installer (recommended)', '67.6 MB · installer'),
        dl('https://dl-setup.slexion.com/airfight/AirFight-Windows-x64.zip', 'fa-brands fa-windows',
           'Windows（64 位）', 'Windows (x64)', 'zip'),
        dl('https://dl-setup.slexion.com/airfight/AirFight-macOS.zip', 'fa-brands fa-apple',
           'macOS', 'macOS', 'zip · 未签名'),
        dl('https://dl-setup.slexion.com/airfight/AirFight-Linux-x64.zip', 'fa-brands fa-linux',
           'Linux（64 位）', 'Linux (x64)', 'zip · 含 run.sh'),
    ],
    '''            <strong>Windows：</strong><span data-en="Run the installer.">直接双击安装器。</span><br>
            <strong data-en="Windows / Linux portable">免安装版：</strong><span data-en="Unzip the whole folder — the data directory must stay next to the executable.">整个文件夹一起解压，数据目录必须和可执行文件放在一起。</span><br>
            <strong>Linux：</strong><span data-en="Run ./run.sh (it re-applies the executable bit and pins SDL to XWayland; set AIRFIGHT_RENDERER=gl or vulkan to pick a graphics API).">运行 <code>./run.sh</code>（会补上执行权限并将 SDL 固定到 XWayland；用 <code>AIRFIGHT_RENDERER=gl</code> / <code>vulkan</code> 切换渲染 API）。</span><br>
            <strong>macOS：</strong><span data-en="Unzip, then right-click the app and choose Open if Gatekeeper blocks it (unsigned build).">解压后若被系统拦下，右键点应用 →「打开」（未做苹果签名）。</span>''',
    [
        ('模块化损伤：机翼、发动机、油箱各算各的，没有全局血条。', 'Modular damage: wings, engine and fuel tank are damaged separately — no global HP bar.'),
        ('真实气动：升力、阻力、抬轮速度随高度气温与机体状态实时变化。', 'Real aerodynamics: lift, drag and rotate speed follow altitude, temperature and airframe condition.'),
        ('AB / RB 两种模式：街机鼠标驾驶，或拟真手动操作。', 'AB &amp; RB modes: mouse-aim arcade or realistic manual controls.'),
        ('完整机场流程：滑跑转向、抬轮、进近接地，还有会开火的防空炮。', 'Full airfield ops: taxi steering, rotation, approach and landing, plus live AA guns.'),
        ('两架战机：P-40 与 Bf 109，各有自己的手感与特性。', 'Two airframes: P-40 and Bf 109, each with its own handling.'),
        ('会避撞的 AI 对手，近距离缠斗不再无脑互撞。', 'AI with mid-air avoidance — no more mindless head-on collisions.'),
    ],
    [
        ('<kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>', '俯仰 / 滚转', 'Pitch / roll'),
        ('<kbd>Q</kbd><kbd>E</kbd>', '方向舵', 'Rudder'),
        ('<kbd>鼠标</kbd>', '瞄准环（驾驶目标）', 'Aim ring (flight target)'),
        ('<kbd>左键</kbd>', '机炮开火', 'Fire guns'),
        ('<kbd>Shift</kbd>', '油门 / WEP', 'Throttle / WEP'),
        ('<kbd>G</kbd>', '起落架', 'Landing gear'),
    ],
    [
        ('系统', 'OS', 'Windows 10 / 11 · macOS 11+ · 主流 Linux x64', 'Windows 10 / 11 · macOS 11+ · mainstream Linux x64'),
        ('显卡', 'GPU', '支持 Vulkan 或 OpenGL 4.5 的独显 / 集显', 'Vulkan or OpenGL 4.5 capable GPU'),
        ('输入', 'Input', '键盘 + 鼠标', 'Keyboard + mouse'),
        ('网络', 'Network', '单机，不需要联网', 'Single player, no network needed'),
    ],
    [
        ('什么时候能拉杆起飞？', 'When can I rotate?', '抬轮速度由气动实时反解，不是固定的 165 km/h——高度、气温、机翼损伤都会改变它。', 'Rotation speed is solved from aerodynamics in real time, not a fixed 165 km/h — altitude, temperature and wing damage all change it.'),
        ('为什么贴地飞顶速比高空低？', 'Why is top speed lower near the ground?', '空气密度随高度递减，低空阻力更大，这是有意为之。', 'Air density drops with altitude, so low-level drag is higher. This is intentional.'),
        ('前量圈里的十字呢？', 'Where is the cross in the lead ring?', '去掉了，圆圈本身就是标记；准星始终跟着机头，不会吸附到前量圈。', 'Removed — the circle itself is the mark. The reticle stays welded to the nose and never snaps to the lead ring.'),
        ('防空炮有盲区吗？', 'Do AA guns have a blind spot?', '有，30 米以内不会开火，低空贴脸扫射可以躲掉。', 'Yes — inside 30 m they will not fire, so very low, close passes can slip through.'),
    ],
)

# ---------------- Spacefight ----------------
spacefight = page(
    'Spacefight 星空大战 — 单机太空 PVE 对战，霓虹星空里迎击敌机编队。Windows / macOS / Linux 免费下载。',
    'Spacefight,星空大战,太空游戏,PVE,射击,Windows,macOS,Linux',
    'Spacefight 星空大战 | Slexion',
    'SPACEFIGHT',
    ('单机太空 PVE · 霓虹星空 · 难度递增', 'Single-player space PVE · neon starfield · escalating difficulty'),
    '''        <p data-en="Spacefight is a single-player space PVE shooter. Pilot a neon fighter deep in the starfield, hold your line against wave after wave of enemy ships, and see how long you can survive as the pressure keeps climbing.">
            纯单机的太空 PVE 对战游戏。驾驶霓虹战机深入星空，迎击一波接一波的敌机编队，在越来越猛的攻势里尽可能撑得更久。
        </p>
        <p style="margin-top:12px" data-en="No account, no network — download, unzip and fly.">
            不需要账号、不需要联网——下载解压就能开打。
        </p>''',
    [('v1.0', ''), ('Windows / macOS / Linux', 'Windows / macOS / Linux'), ('单机 PVE', 'Single player PVE'), ('免费', 'Free')],
    [
        dl('https://dl-setup.slexion.com/SpacefightUnity/1.0/file.zip', 'fa-brands fa-windows',
           'Windows（64 位）', 'Windows (x64)', '40.7 MB · zip'),
        dl('https://dl-setup.slexion.com/spacefight/Spacefight-macOS.zip', 'fa-brands fa-apple',
           'macOS', 'macOS', 'zip · 未签名'),
        dl('https://dl-setup.slexion.com/spacefight/Spacefight-Linux-x64.zip', 'fa-brands fa-linux',
           'Linux（64 位）', 'Linux (x64)', 'zip'),
    ],
    '''            <strong data-en="Portable, no install">免安装版：</strong><span data-en="Unzip the whole folder and run the executable inside. Keep the data directory next to it.">整个文件夹一起解压，运行里面的可执行文件；数据目录要和它放在一起。</span><br>
            <strong>macOS：</strong><span data-en="Unzip, then right-click the app and choose Open if Gatekeeper blocks it (unsigned build).">解压后若被系统拦下，右键点应用 →「打开」（未做苹果签名）。</span><br>
            <strong>Linux：</strong><span data-en="Run the bundled launcher; if the executable bit is lost on an NTFS/network share, run chmod +x first.">运行附带的启动脚本；若从 NTFS / 网络共享解压丢失执行权限，先 <code>chmod +x</code>。</span>''',
    [
        ('纯单机 PVE，下载解压即玩，无账号、无联网依赖。', 'Pure offline PVE — download, unzip and play, no account or network required.'),
        ('霓虹赛博星空：星点、星云与行星背景。', 'Neon cyberpunk starfield with stars, nebulae and planets.'),
        ('敌机一波波来袭，速度与密度随时间递增。', 'Wave after wave of enemies, faster and denser over time.'),
        ('键鼠操控，界面参数实时生效。', 'Keyboard and mouse controls; tuning changes apply instantly.'),
    ],
    [
        ('<kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>', '移动飞船', 'Move ship'),
        ('<kbd>鼠标</kbd>', '拖动屏幕移动', 'Drag to move'),
        ('<kbd>空格</kbd>', '射击（自动开火）', 'Shoot (auto fire)'),
        ('<kbd>P</kbd>', '暂停', 'Pause'),
    ],
    [
        ('系统', 'OS', 'Windows 10 / 11 · macOS 11+ · 主流 Linux x64', 'Windows 10 / 11 · macOS 11+ · mainstream Linux x64'),
        ('显卡', 'GPU', '支持 OpenGL 4.5 / Vulkan 的独显或集显', 'OpenGL 4.5 / Vulkan capable GPU'),
        ('输入', 'Input', '键盘 + 鼠标', 'Keyboard + mouse'),
        ('网络', 'Network', '不需要联网', 'No network needed'),
    ],
    [
        ('参数改了要重开吗？', 'Do tuning changes need a restart?', '不用，游戏内参数实时生效，并会自动保存。', 'No — tuning applies instantly in-game and is saved automatically.'),
        ('有联机吗？', 'Is there multiplayer?', '没有，这是纯单机 PVE。想要联机可以看看 CyberCheese。', 'No, this is single-player PVE. For multiplayer, check out CyberCheese.'),
    ],
)

# ---------------- Slexion Browser ----------------
browser = page(
    'Slexion Browser — 基于 Chromium 159 的轻量级浏览器，Qt Widgets 原生界面。Windows / macOS / Linux 免费下载。',
    'Slexion Browser,Chromium,浏览器,Qt,轻量,Windows,macOS,Linux',
    'Slexion Browser | Slexion',
    'SLEXION_BROWSER',
    ('基于 Chromium 159 · 轻量浏览器', 'Built on Chromium 159 · lightweight browser'),
    '''        <p data-en="Slexion Browser is a lightweight browser built on the Chromium 159 engine, with a clean, unbloated interface: fast rendering, full compatibility with modern web pages, and no bundled junk.">
            一款基于 Chromium 159 内核的轻量级浏览器：高速渲染、稳定兼容现代网页，界面干净不臃肿，没有乱七八糟的捆绑。
        </p>
        <p style="margin-top:12px" data-en="Windows gets a full installer and Linux gets a deb package; macOS is coming soon.">
            Windows 提供完整安装器，Linux 提供 deb 安装包；macOS 即将推出。
        </p>''',
    [('v1.0', ''), ('Windows / macOS / Linux', 'Windows / macOS / Linux'), ('Chromium 159', 'Chromium 159'), ('免费', 'Free')],
    [
        dl('https://dl-setup.slexion.com/msi/SlexionBrowser-Setup.exe', 'fa-solid fa-download',
           'Windows 安装版（推荐）', 'Windows installer (recommended)', '199.3 MB · installer'),
        dl('https://dl-setup.slexion.com/browser/SlexionBrowser-macOS.zip', 'fa-brands fa-apple',
           'macOS', 'macOS', 'zip · 未签名'),
        dl('https://dl-setup.slexion.com/msi/SlexionBrowser-Linux-x64.deb', 'fa-brands fa-linux',
           'Linux x64（deb 安装包）· 新', 'Linux x64 (deb) — new', '137.0 MB · Debian / Ubuntu'),
    ],
    '''            <strong>Windows：</strong><span data-en="Run the installer and follow the prompts.">双击安装器，按提示完成安装。</span><br>
            <strong>macOS：</strong><span data-en="Unzip, then right-click the app and choose Open if Gatekeeper blocks it (unsigned build).">解压后若被系统拦下，右键点应用 →「打开」（未做苹果签名）。</span><br>
            <strong>Linux：</strong><span data-en="Install the deb with sudo apt install ./SlexionBrowser-Linux-x64.deb, then run slexion-browser.">终端运行 <code>sudo apt install ./SlexionBrowser-Linux-x64.deb</code>，之后执行 <code>slexion-browser</code>。</span><br>
            <strong>更新频率：</strong><span data-en="Linux builds are updated every 3 months; Windows builds are updated every 20 days.">Linux 版每 3 个月更新一次，Windows 版每 20 天更新一次。</span>''',
    [
        ('Chromium 159 内核，完整兼容现代网页标准。', 'Chromium 159 engine — fully compatible with modern web standards.'),
        ('原生界面，轻量流畅，启动快。', 'Native UI — lightweight, responsive and quick to start.'),
        ('干净无捆绑，无广告弹窗。', 'Clean experience, no bundled junk or ad popups.'),
        ('标准浏览功能：标签页、书签、历史、下载管理。', 'Standard browsing: tabs, bookmarks, history and downloads.'),
    ],
    [
        ('<kbd>Ctrl</kbd>+<kbd>T</kbd>', '新建标签页', 'New tab'),
        ('<kbd>Ctrl</kbd>+<kbd>L</kbd>', '聚焦地址栏', 'Focus address bar'),
        ('<kbd>Ctrl</kbd>+<kbd>W</kbd>', '关闭标签页', 'Close tab'),
        ('<kbd>Ctrl</kbd>+<kbd>H</kbd>', '历史记录', 'History'),
    ],
    [
        ('系统', 'OS', 'Windows 10 / 11 · macOS 11+ · 主流 Linux x64', 'Windows 10 / 11 · macOS 11+ · mainstream Linux x64'),
        ('内存', 'RAM', '建议 4 GB 以上', '4 GB or more recommended'),
        ('架构', 'Arch', 'x86_64（64 位）', 'x86_64 (64-bit)'),
        ('网络', 'Network', '上网需要网络连接', 'Internet connection for browsing'),
    ],
    [
        ('和 Chrome 有什么区别？', 'How is it different from Chrome?', '同为 Chromium 内核，但界面更干净、体积更小、没有额外捆绑。', 'Same Chromium engine, but a cleaner UI, smaller footprint and no extra bundled software.'),
        ('macOS 版为什么打不开？', 'Why will the macOS build not open?', '未做苹果签名，首次打开需右键 →「打开」；若仍被拦，可在系统设置里放行。', 'It is unsigned — right-click and choose Open the first time; if still blocked, allow it in System Settings.'),
    ],
)

for name, content in [('airfight', airfight), ('spacefight', spacefight), ('browser', browser)]:
    path = os.path.join(BASE, name + '.html')
    io.open(path, 'w', encoding='utf-8', newline='\n').write(content)
    print('wrote', path, len(content))
