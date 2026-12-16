<div align="center">
  <img src="./public/logo.svg" width="96" alt="Sat-Hunter Logo" />
  <h1>Sat-Hunter</h1>
  <p>
    <b>区域卫星瓦片底图下载器 · 在线网页版 &amp; Windows 本地 GeoTIFF 下载器</b>
    <br/>
    支持多源卫星底图浏览、行政区/矩形/CAD 红线裁剪、GCJ-02 近似纠偏、CGCS2000 投影重采样与大图分幅续传
  </p>

  <p>
    <a href="https://shawnhan45.github.io/sat-hunter/">
      <img src="https://img.shields.io/badge/在线体验-GitHub%20Pages-2563EB?style=flat-square" alt="Online Demo">
    </a>
    <a href="https://github.com/shawnhan45/sat-hunter/releases">
      <img src="https://img.shields.io/badge/Windows%20x64-本地下载器-059669?style=flat-square" alt="Windows Release">
    </a>
    <a href="./LICENSE">
      <img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg?style=flat-square" alt="License">
    </a>
    <img src="https://img.shields.io/badge/vue-3.5-42b883.svg?style=flat-square" alt="Vue 3">
    <img src="https://img.shields.io/badge/python-3.12%2B-3776AB.svg?style=flat-square" alt="Python">
  </p>
</div>

---

## ✨ 功能概览

Sat-Hunter 提供 **在线网页端（即开即用）** 与 **Windows 本地桌面端（免安装便携包，突破浏览器画布内存上限）** 两种协同工作模式：

| 能力项 | 在线网页版（GitHub Pages） | Windows 本地下载器（v2.0+） |
| :--- | :--- | :--- |
| **运行方式** | 浏览器直接打开，零安装 | 下载单文件 `SatHunter-Windows-x64-v*.exe` 双击即用（免安装、免装 GDAL） |
| **支持图源** | 高德、天地图、Google 卫星、ESRI 卫星/萤火虫/地形/灰底（8 种） | **全部 8 种图源**（支持纯影像 / 影像＋路网注记 / 仅透明注记） |
| **选区方式** | 全国省/市/区县轮廓搜索（支持名称/区划代码）、地图矩形框选、常用范围收藏 | 本机浏览器联动框选（**矩形 & 行政区精准裁剪**）、加载 `.satjob.json` / `.satregion`、**导入 CAD `.dwg` / `.shp` 闭合红线** |
| **输出格式** | `GeoTIFF`（WGS84 经纬度）或 `PNG` | 流式分块 `GeoTIFF` / `BigTIFF`（兼容 ArcMap 10.2+ / ArcGIS Pro / QGIS） |
| **输出坐标系** | `EPSG:4326`（WGS84，可选大陆 GCJ-02 近似纠偏） | `EPSG:4326`、`EPSG:4490`（CGCS2000 经纬度）、`EPSG:4526` / `4547`（CGCS2000 3度带） |
| **大图与续传** | 受浏览器 Canvas 限制（建议 ≤ 1500 张瓦片、单边 ≤ 16384 px） | SQLite 瓦片缓存、断点续传、空间预检、可按 `4096 / 8192 / 16384` 像素自动分幅 |

---

## 🚀 快速使用

### 方式一：在线网页直接下载（适合中小范围快速出图）

1. 打开在线页面：**https://shawnhan45.github.io/sat-hunter/**
2. **选择范围**：在左侧「选区范围」切换 **行政区轮廓**（支持省/市/区县名称与 6 位行政区划代码检索）或点击 **矩形框选** 在地图上画框；常用矩形可一键存入 **收藏夹**。
3. **选择底图与参数**：切换底图图源、拖动导出级别（`Z6–Z18`，支持一键同步当前地图浏览级别）、选择图层内容与 `GeoTIFF / PNG` 格式。
4. **导出成果**：
   - 范围适中时，直接点击 **浏览器下载 (GeoTIFF/PNG)**；
   - 若瓦片量超过浏览器画布上限（`> 1500` 张或单边 `> 16384 px`），底部右侧会自动出现 **导出本地任务** 按钮，可生成 `.satjob.json`（支持全部 8 种底图、矩形框选与行政区多边形裁剪）交由 Windows 本地下载器高速拼接。

### 方式二：Windows 本地 GeoTIFF 下载器（适合超大图、CGCS2000 投影与规划红线）

1. 前往 [Releases](https://github.com/shawnhan45/sat-hunter/releases/latest) 直接下载单文件 **`SatHunter-Windows-x64-v*.exe`**，双击即可运行（无需解压或安装 Python/GDAL）。
2. **地图联动框选**：
   - 点击下载器中的 **「Chrome 框选」**，会自动打开本机离线框选页面；
   - 任意选择 8 种底图并搜索行政区或绘制矩形，点击网页底部 **「发送到本地下载器 (GeoTIFF)」**，桌面端将自动弹出任务确认框。
   - 若已在本地下载器填写了天地图服务端 `tk`，本机框选网页会自动通过本地代理预览天地图，无需再单独申请和填写浏览器端 `tk`。
3. **导入 CAD / SHP 规划红线**（需本机装有 ArcGIS Desktop Python 2.7 `ArcPy`，默认探测 `C:\Python27\ArcGIS*\python.exe`，亦可通过环境变量 `SAT_ARCPY` 指定）：
   - 点击 **「导入 DWG / SHP」**（ArcGIS 10.2 建议另存为 DWG 2010 模型空间独立闭合多段线）；
   - 选择图层与范围（支持 `Ctrl` 多选），核对原始坐标系（如 `4526` 带号坐标 vs `4547` 无带号 114° 中央经线坐标）及外扩距离；
   - 点击 **「地图预览」** 核对位置无误后，点击 **「使用此范围」**。
4. **分幅、缓存与续传**：
   - ArcGIS 10.2 建议分幅边长选 `8192` 像素，超过单幅时会自动输出至同名文件夹；
   - 默认下载成功后自动清理临时 `.sat-cache`，暂停或网络中断的任务再次点击「开始 / 继续下载」即可仅补齐缺失瓦片与分块进度；
   - 天地图密钥采用当前 Windows 账户 DPAPI 加密存储于 `%LOCALAPPDATA%\SatHunterLocal`（网页端预览用浏览器端 `tk`，桌面端下载用服务端 `tk`）。详细说明参见 [使用说明.txt](./使用说明.txt)。

---

## 🛠️ 本地开发与打包构建

### 环境要求

- **前端网页**：Node.js `20+`（CI 使用 `24`）、`pnpm 10+`
- **桌面端打包**：Windows x64 Python `3.12+`（CI 使用 `3.14`）

### 常用命令

```bash
# 1. 安装前端依赖并启动本地开发服务器
pnpm install --frozen-lockfile
pnpm run dev

# 2. 类型检查与前端生产构建（输出至 dist/）
pnpm run build

# 3. 封装 Windows x64 单文件可执行程序（生成 SatHunter-Windows-x64-v*.exe）
python -m pip install -r requirements.txt pyinstaller
python bundle.py

# 4. 运行自动化回归验证（裁剪投影、分幅一致性、缓存续传、本机回传桥接）
$env:PYTHONPATH = "desktop"
python -B tests/smoke.py
python -B tests/cache.py
python -B tests/bridge.py
```

### CI / CD 发布流程

- **日常更新网页（GitHub Pages）**：推送代码至 `main` 分支（或在 Actions 页面手动触发），GitHub Actions 会自动编译前端并发布至 `gh-pages` 分支。
- **发布桌面版单文件 EXE（GitHub Releases）**：更新 `package.json` 中的 `version` 后，推送 `v*` 标签（如 `git tag v2.0.0 && git push origin v2.0.0`），Actions 将同时更新 GitHub Pages 并自动打包上传 `SatHunter-Windows-x64-v*.exe` 至 Releases。

---

## ⚠️ 注意事项与致谢

- 本工具所调用的地图瓦片服务均来自公开第三方图源（高德、天地图、Google、ESRI 等），请遵守各图源服务条款与配额要求，仅供学习、科研与规划辅助制图参考。
- 高德底图的 `GCJ-02 -> WGS84` 为近似纠偏算法，高精度工程定界请务必对照实测已知控制点校核。
- 本项目前端演进自 [knight-L/sat-hunter](https://github.com/knight-L/sat-hunter)，遵循 [Apache License 2.0](./LICENSE) 开源许可。
