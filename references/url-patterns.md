# 3GPP URL Patterns Reference

> 供 fetch.py / download action 使用的 URL 构造规则。所有路径均为官方来源。

## 1. Metadata / Version 查询（portal）

```
# 规范详情页（含版本列表）
https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=<ID>

# 规范搜索 API（返回 JSON/HTML）
https://portal.3gpp.org/Specifications/

# ETSI 下载落点
https://portal.etsi.org/new3g/specs/download.htm
```

> `specificationId` 是 portal 内部 ID，不等于 spec number。需先搜索得到。

---

## 2. FTP Archive（文档 ZIP 下载，primary）

### 路径规则
```
https://www.3gpp.org/ftp/Specs/archive/<series>_series/<spec_num>/<zip_filename>
```

### 参数说明
| 参数 | 说明 | 示例 |
|------|------|------|
| `<series>` | spec number 的整数部分（小数点前） | 29（对应 29.500）|
| `<spec_num>` | 完整 spec number（含小数点） | 29.500 |
| `<zip_filename>` | `<spec_num_nodot>-<version_encoded>.zip` | 29500-i90.zip |

### version 编码规则
3GPP 文件名中 version `X.Y.Z` 编码为十六进制：
```
X → 十六进制（十进制直接用，但 10+ 用字母）
Y → 单字符（0-9 对应 0-9，10=a, 11=b ...）
Z → 单字符（同上）

例：17.9.0 → h90（17=h, 9=9, 0=0）
例：17.10.0 → ha0（17=h, 10=a, 0=0）
例：18.2.1 → i21（18=i, 2=2, 1=1）
例：18.8.0 → i80（18=i, 8=8, 0=0）
例：19.2.0 → j20（19=j, 2=2, 0=0）
例：16.10.0 → ga0（16=g, 10=a, 0=0）
```

### 构造示例
```
TS 29.500 v17.9.0:
  series=29, spec_num=29.500, version=17.9.0 → h90
  → https://www.3gpp.org/ftp/Specs/archive/29_series/29.500/29500-h90.zip

TS 38.211 v18.8.0:
  series=38, spec_num=38.211, version=18.8.0 → i80
  → https://www.3gpp.org/ftp/Specs/archive/38_series/38.211/38211-i80.zip

TS 38.331 v17.3.0:
  series=38, spec_num=38.331, version=17.3.0 → h30
  → https://www.3gpp.org/ftp/Specs/archive/38_series/38.331/38331-h30.zip

TS 23.501 v17.9.0:
  series=23, spec_num=23.501, version=17.9.0 → h90
  → https://www.3gpp.org/ftp/Specs/archive/23_series/23.501/23501-h90.zip
```

### 目录列表（用于版本发现）
```
https://www.3gpp.org/ftp/Specs/archive/<series>_series/<spec_num>/
```
返回 HTML 目录，解析 `<a href>` 即可列出所有可用 ZIP。

---

## 3. Change Request (CR) 列表

```
# CR 压缩包目录（含各版本 CR 文档）
https://www.3gpp.org/ftp/Specs/archive/<series>_series/<spec_num>/

# 文件名模式：<spec_num_nodot>CR<cr_num>r<rev>.zip 或 .doc/.docx
```

> CR 列表也可从 portal.3gpp.org 的 Change Requests 页面查询（含结构化数据）。

---

## 4. 常用 Series 速查

| Series | 内容 | 典型规范 |
|--------|------|---------|
| 21 | Release 描述/综述 | TR 21.905 |
| 23 | 核心网架构/流程 | TS 23.501, TS 23.502 |
| 24 | 协议层（UE-CN） | TS 24.501 |
| 26 | 编解码/多媒体 | TS 26.071 |
| 29 | 核心网接口/SBA | TS 29.500, TS 29.571 |
| 33 | 安全 | TS 33.501 |
| 36 | LTE RAN | TS 36.331, TS 36.413 |
| 38 | NR RAN | TS 38.331, TS 38.413 |

---

## 5. robots.txt 检查点

实现前必须检查：
```
https://www.3gpp.org/robots.txt
https://portal.3gpp.org/robots.txt
https://portal.etsi.org/robots.txt
```

遵守规则：若 `/ftp/` 路径被 disallow，则不下载 ZIP，返回 `ROBOTS_RESTRICTED` 并给用户手动下载链接。

---

## 6. ZIP 内容结构（典型）

```
29500-i90.zip
└── 29500-i90.docx        # Word 格式（主要）
或
└── 29500-i90.pdf         # PDF（部分规范）
```

- 优先使用 `.docx`（结构化，章节层级清晰）
- `.pdf` 作为 fallback（注意扫描件/加密 PDF 会触发 `EXTRACT_FAILED`）
