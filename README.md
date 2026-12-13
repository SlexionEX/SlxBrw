# SlxBrw — Slexion Browser 的定制层

> **Slexion Browser** 是一款基于 Chromium 159 的定制浏览器，官网 <https://www.slexion.com/>。
> 本仓库公开的是**把一棵上游 Chromium 源码树改造成 Slexion Browser 的全部可复现工序**：
> 重品牌脚本链、安装器 / 打包器源码、站点页面与安装脚本。

Chromium 本体是上游项目，**不在本仓库**（体积 30 GB+、文件数百万，且绝大部分与上游逐位相同）。
本仓库提供的是**在任意一棵干净的 Chromium checkout 上重跑一遍，就能得到同样结果的脚本链**。

## 成品预览

| 首页 | 新标签页 | About 页 |
|---|---|---|
| ![首页](docs/screenshot_home.png) | ![新标签页](docs/screenshot_newtab.png) | ![About 页](docs/screenshot_about.png) |

---

## 一、仓库结构

```
SlxBrw/
├── brandwork/          重品牌工序脚本（Python）+ 生成的资源 ID 映射表
│   ├── _paths.py       统一的路径解析（SLX_CHROMIUM_SRC / SLX_BRANDWORK）
│   ├── degoogle.py         ① 剥掉用户可见文案里的 Google / Chrome 字样
│   ├── rebrand_strings.py  ② 定点替换产品名（Chromium → Slexion Browser）
│   ├── rebrand_v2.py       ②' .grd + 全部 .xtb 批量重品牌
│   ├── dedupe_xtb.py       ③ 去重：重品牌后不同 message 会撞成同一个 id
│   ├── about_ids.py        ④ About 页文案改动后同步 .xtb 的 message id
│   ├── about_locales.py    ⑤ 所有语种的版权 / 公司名对齐到新品牌
│   ├── about_zh.py         ⑥ 重写 zh-CN 的 About 页文案
│   ├── remap_ids.py        ⑦ 用 grit 重算 id 并回填所有 .xtb
│   ├── remap_ids2.py       ⑦' 逆向还原原文再重算 id（更稳的主路径）
│   ├── sync_ids.py         ⑦'' 快照 / 同步 id 的通用工具
│   ├── make_icons.py       ⑧ 生成霓虹图标并就地替换 Chromium 图标资源
│   ├── rebrand_all_icons.py⑨ 替换剩余的 WebUI / macOS / Android 图标
│   ├── make_ntp_logo.py / patch_ntp_logo.py  ⑩ 新标签页 Logo
│   ├── pakdump.py          Chromium .pak (data_pack v5) 读取器
│   ├── audit_light.py      审计 chrome:// 页面在深色主题下的浅色大色块
│   ├── cdp_*.py            DevTools Protocol 调试助手（截图 / 求值 / 抓状态）
│   ├── verify_*.py         验证 slexion:// 别名与 WebUI 皮肤是否真的生效
│   ├── ids_*.json          各阶段生成的 message-name → id 映射表
│   └── oldapp/             改动前的 Chromium 原始 .grd / .grdp（用于比对）
├── installer/           SlxSetup：Qt6 QML 图形安装器（C++）
├── packaging/           离线安装包的两条产线
│   ├── make_package.py      payload 打包（Qt 安装器 + 尾部 payload 合并）
│   ├── sfx_pack.py          单文件自解压安装包（纯 Win32 stub）
│   └── sfx/                 自解压 stub 源码（C++，MinGW 编译）
├── inno/                slxbrw.iss：Inno Setup 安装脚本
├── site/                官网的浏览器下载页 / 产品页
├── docs/                截图
├── LICENSE              本仓库自有代码：MIT
├── LICENSE.chromium    Chromium 上游许可：BSD-3-Clause
└── NOTICE               第三方归属声明
```

---

## 二、准备工作

| 依赖 | 说明 |
|---|---|
| Python 3.8+ | 脚本语言（图标生成需要 `Pillow`） |
| Chromium 源码 checkout | 建议与本仓库同级放置，目录名为 `src` |
| `websocket-client` | 仅 `cdp_*.py` / `audit_light.py` 需要 |
| Qt 6 + CMake + Ninja | 仅编译 `installer/` 需要 |
| MinGW g++ | 仅编译 `sfx/` stub 需要 |
| Inno Setup 6 | 仅编译 `inno/slxbrw.iss` 需要 |

**指定 Chromium 源码树**（二选一）：

```bash
# 方式一：环境变量
export SLX_CHROMIUM_SRC=/path/to/chromium/src        # bash
set SLX_CHROMIUM_SRC=D:\Chromium\src                 # cmd

# 方式二：与本仓库同级放置，把 chromium checkout 命名为 src
```

未指定时会自动回退到 `../src`；两者都没有时脚本会给出明确报错而不是静默失败。

---

## 三、重品牌工序

所有脚本都**就地修改 Chromium 源码树**，顺序不可随意调换（后面的工序依赖前面产生的 id 映射表）。

```bash
cd brandwork

# ① 剥离 Google / Chrome 文案（只动文本节点，不碰标签 / 属性 / 注释 / message 名）
python degoogle.py

# ② 产品名重品牌：Chromium → Slexion Browser
python rebrand_strings.py         # 定点替换 .grd
python rebrand_v2.py              # .grd + 全部 .xtb 批量替换

# ③ 重品牌后多个 message 撞成同一个 id，grit 会断言失败 —— 必须去重
python dedupe_xtb.py

# ④⑤⑥ About 页：文案改动 → id 同步 → 全语种对齐 → zh-CN 重写
python about_ids.py save about_old_ids.json
#   （编辑 chrome/app/chromium_strings.grd 中的 About 页文案之后）
python about_ids.py apply about_old_ids.json
python about_locales.py
python about_zh.py

# ⑦ 把新 id 回填到所有 .xtb，否则翻译静默回退成英文
python remap_ids2.py              # 主路径：逆向还原原文再重算
# 或：python remap_ids.py         # 旧路径：解析新旧 .grd 配对

# ⑧⑨⑩ 图标与新标签页
python make_icons.py              # 霓虹圆形 mark，8x 超采样
python rebrand_all_icons.py       # WebUI / macOS / Android 剩余图标
python patch_ntp_logo.py          # 新标签页 Logo

# 校验
python verify_slexion_alias.py    # slexion:// → chrome:// 别名是否真的能打开
python verify_webui_skin.py       # 每个 chrome:// 页面的皮肤是否真的落地
python audit_light.py             # 深色主题下的浅色大色块审计
```

> **关于 message id**：grit 用「原文文本的哈希」当 message id。改了文案 = id 变了 =
> 所有语种的翻译条目对不上，**界面不报错，只是悄悄变回英文**。这就是第 ③④⑦ 步存在的原因。

---

## 四、安装器与打包

仓库里有**两条产线**，互不依赖，可单独使用。

### 4.1 产线 A：Qt 安装器 + payload（`packaging/make_package.py`）

```bash
# 1) 编译图形安装器（Qt6 QML）
cmake -S installer -B packaging/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build packaging/build

# 2) 把浏览器产物放进 staging 目录
#    packaging/staging/  ← 浏览器文件（会被原样打进 payload）

# 3) 打包
python packaging/make_package.py \
    --staging packaging/staging \
    --setup   packaging/build/SlxSetup.exe \
    --out-dir packaging/dist
# 产物：payload.bin + SlexionBrowser-Setup.exe
```

`make_package.py` 的容器格式（整数一律小端，**只有 qCompress 的长度前缀是大端**）：

```
"SLXPAY01"    8 字节 magic
u32           格式版本（1）
u32           条目数
u64           全部条目的原始总大小
  重复条目:
    u32       名称长度（UTF-8，'/' 分隔）
    u64       该条目的原始总大小
    u32       打包块大小
    u32       块数
    char[]    相对路径
      重复块:
        u8    方法：0 = 存储，1 = zlib（与 qCompress 兼容）
        u32   存储大小
        u32   原始大小
        char[] 块数据
```

> 头部是 `struct.pack("<IIQ", ...)`，**`<` 前缀关闭了对齐填充**
> （`I(4) + I(4) + Q(8) = 16` 正好整除），所以 `total_raw` 紧跟在 `条目数` 之后，
> 中间没有 padding 字节。

末尾 32 字节尾标：

```
"SLXTRAIL"    8 字节
u64           payload 在文件内的偏移
u64           payload 大小
"SLXEND!!"    8 字节
```

### 4.2 产线 B：单文件自解压安装包（`packaging/sfx_pack.py`）

Qt 程序在 Qt 运行库就位之前跑不起来，所以这条产线用一个**不依赖 Qt、静态 CRT 的纯 Win32 stub**：
把自己身上挂着的压缩包解到 `%TEMP%`，拉起真正的安装器，等它退出，再清掉临时目录。

```bash
export SLX_MINGW_BIN=/path/to/mingw/bin     # 指向 g++.exe / windres.exe 所在目录

# packaging/setup_runtime/  ← 放 SlexionBrowser-Setup.exe 及其运行库
python packaging/sfx_pack.py
# 产物：packaging/SlexionBrowser-Setup-Single.exe
```

stub 的容器格式：

```
"SLXSFX01"    8 字节 magic
u32           版本（1）
u32           条目数
u64           原始总大小
  重复条目:
    u32       名称长度（UTF-8，'/' 分隔）
    u32       方法：0 = 存储，1 = XPRESS-Huffman
    u64       原始大小
    u64       存储大小
    char[]    相对路径
    char[]    数据
```

末尾 32 字节尾标：

```
"SLXSFXT1"    8 字节
u64           blob 偏移
u64           blob 大小
"SLXSFXEN"    8 字节
```

### 4.3 Inno Setup 安装包

```bash
iscc /DBuildRoot="<浏览器产物目录>" inno/slxbrw.iss
```

---

## 五、站点页面

`site/` 是官网的浏览器下载页与产品页，`site/gen_pages.py` 用 `site/_template_head.txt`
作为模板头生成产品详情页。页面里引用了 `/navbar.js`、`/i18n.js`、`/account.js`
等站点自身的静态资源，它们托管在官网根目录，不在本仓库内。

---

## 六、许可

| 范围 | 许可 |
|---|---|
| 本仓库自有的脚本、安装器、打包器、站点页面 | **MIT**（见 `LICENSE`） |
| `brandwork/oldapp/*.grd`、`*.grdp`（Chromium 原始文案） | Chromium 上游许可 **BSD-3-Clause**（见 `LICENSE.chromium`） |
| Chromium 本体及其第三方组件 | 各 `third_party/` 目录内的许可文件，随上游源码树分发 |

> 派生出并分发 Chromium 修改版时，**必须保留上游的版权声明与 BSD-3-Clause 许可文本**。

---

## 七、致谢

- **Chromium Project** —— 浏览器内核与 WebUI（BSD-3-Clause）
- **UUP dump**（abbodi1406）—— 与 UUP 转换相关的工作在 UupIsoMaker 仓库中引用
