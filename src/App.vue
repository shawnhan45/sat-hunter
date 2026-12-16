<template>
  <div
    class="relative flex h-screen w-screen overflow-hidden font-sans text-slate-700 bg-slate-100 dark:bg-slate-950 dark:text-slate-200">
    <!-- Floating Reopen Pill when Sidebar is Collapsed -->
    <button
      v-if="sidebarCollapsed"
      type="button"
      title="展开设置面板"
      class="fixed top-3 left-14 z-1000 flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white/95 dark:bg-slate-900/95 backdrop-blur border border-slate-200/90 dark:border-slate-700 shadow-lg text-sm font-semibold text-slate-800 dark:text-slate-100 hover:border-blue-400 dark:hover:border-blue-500 cursor-pointer transition-all"
      @click="sidebarCollapsed = false">
      <svg
        width="18"
        height="18"
        viewBox="0 0 100 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg">
        <circle cx="50" cy="50" r="35" stroke="#3B82F6" stroke-width="4" stroke-dasharray="6 6" />
        <circle cx="50" cy="50" r="22" fill="#DBEAFE" />
        <path
          d="M50 35V65M50 65L40 55M50 65L60 55"
          stroke="#1D4ED8"
          stroke-width="7"
          stroke-linecap="round"
          stroke-linejoin="round" />
      </svg>
      <span>展开面板</span>
      <span
        v-if="tileCount > 0"
        class="px-1.5 py-0.5 rounded bg-blue-50 text-blue-600 dark:bg-blue-500/20 dark:text-blue-300 tabular-nums">
        {{ tileCount }} 瓦片
      </span>
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="14"
        height="14"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round">
        <polyline points="9 18 15 12 9 6"></polyline>
      </svg>
    </button>

    <!-- Left Workbench Sidebar -->
    <aside
      v-show="!sidebarCollapsed"
      class="flex flex-col w-[388px] max-w-[92vw] shrink-0 h-full bg-white dark:bg-slate-900 border-r border-slate-200/90 dark:border-slate-800 shadow-xl z-1000 select-none">
      <!-- Compact Header (52px) -->
      <header
        class="h-[52px] px-3.5 shrink-0 border-b border-slate-200/80 dark:border-slate-800 flex justify-between items-center">
        <div class="flex items-center gap-2 min-w-0">
          <svg
            width="30"
            height="30"
            viewBox="0 0 100 100"
            fill="none"
            class="shrink-0"
            xmlns="http://www.w3.org/2000/svg">
            <circle
              cx="50"
              cy="50"
              r="36"
              stroke="#3B82F6"
              stroke-width="3"
              stroke-dasharray="5 5" />
            <circle cx="50" cy="50" r="22" fill="#DBEAFE" />
            <path
              d="M50 35V65M50 65L40 55M50 65L60 55"
              stroke="#1D4ED8"
              stroke-width="6"
              stroke-linecap="round"
              stroke-linejoin="round" />
            <rect x="75" y="25" width="11" height="11" rx="2.5" fill="#1D4ED8">
              <animateTransform
                attributeName="transform"
                type="rotate"
                from="0 50 50"
                to="360 50 50"
                dur="12s"
                repeatCount="indefinite" />
            </rect>
          </svg>
          <h1 class="text-base font-bold text-slate-800 dark:text-slate-100 truncate">
            卫星底图下载器
          </h1>
          <span
            class="shrink-0 text-xs font-semibold px-2 py-0.5 rounded-md"
            :class="
              session
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/70 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30'
                : 'bg-blue-50 text-blue-700 border border-blue-200/70 dark:bg-blue-500/15 dark:text-blue-300 dark:border-blue-500/30'
            ">
            {{ session ? "本地连接 2.0.1" : "Pro" }}
          </span>
        </div>

        <div class="flex items-center gap-1 shrink-0">
          <!-- Windows Desktop EXE Download Link (Online Web Mode) -->
          <a
            v-if="!session"
            :href="releaseDownloadUrl"
            target="_blank"
            rel="noopener noreferrer"
            title="下载 Windows 本地下载器 (.exe)，支持超大图分幅、CGCS2000 投影与 CAD 红线"
            class="h-7 px-2 rounded-lg flex items-center gap-1 text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200/80 hover:bg-emerald-100 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30 dark:hover:bg-emerald-500/25 transition-colors">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="12"
              height="12"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
              <polyline points="7 10 12 15 17 10"></polyline>
              <line x1="12" y1="15" x2="12" y2="3"></line>
            </svg>
            <span>本地版</span>
          </a>

          <!-- Theme Toggle -->
          <button
            type="button"
            :title="isDark ? '切换为亮色模式' : '切换为暗色模式'"
            class="w-7 h-7 rounded-lg flex items-center justify-center text-slate-500 hover:text-slate-800 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-slate-100 dark:hover:bg-slate-800 cursor-pointer transition-colors"
            @click="toggleDark">
            <svg
              v-if="!isDark"
              xmlns="http://www.w3.org/2000/svg"
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round">
              <circle cx="12" cy="12" r="4"></circle>
              <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"></path>
            </svg>
            <svg
              v-else
              xmlns="http://www.w3.org/2000/svg"
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round">
              <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
            </svg>
          </button>

          <!-- Collapse Sidebar -->
          <button
            type="button"
            title="收起侧边栏，全屏浏览地图"
            class="w-7 h-7 rounded-lg flex items-center justify-center text-slate-500 hover:text-slate-800 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-slate-100 dark:hover:bg-slate-800 cursor-pointer transition-colors"
            @click="sidebarCollapsed = true">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="15"
              height="15"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round">
              <polyline points="15 18 9 12 15 6"></polyline>
            </svg>
          </button>
        </div>
      </header>

      <!-- Compact Main Controls -->
      <div class="flex-1 px-3.5 py-2.5 flex flex-col gap-2.5 overflow-y-auto custom-scrollbar">
        <!-- Section 1: 选区范围 (Unified Tabs) -->
        <section
          class="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/35 p-2.5">
          <div class="flex items-center justify-between gap-2 mb-2">
            <span class="text-sm font-semibold text-slate-800 dark:text-slate-100">
              1. 选区范围
            </span>
            <div class="flex items-center gap-1 min-w-0">
              <span
                class="text-xs font-medium px-2 py-0.5 rounded-full truncate max-w-[185px]"
                :class="
                  currentMode === 'polygon'
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/80 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30'
                    : currentMode === 'rect'
                      ? 'bg-blue-50 text-blue-700 border border-blue-200/80 dark:bg-blue-500/15 dark:text-blue-300 dark:border-blue-500/30'
                      : 'bg-slate-200/70 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                ">
                {{ selectionBadgeText }}
              </span>
              <button
                v-if="currentMode"
                type="button"
                title="清空当前选区"
                :disabled="isDownloading"
                class="px-1.5 py-0.5 rounded text-xs text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:text-rose-400 dark:hover:bg-rose-500/15 cursor-pointer transition-colors disabled:opacity-40"
                @click="clearSelection">
                清除
              </button>
            </div>
          </div>

          <!-- 3-Way Segmented Control -->
          <div
            class="grid grid-cols-3 gap-1 p-0.5 rounded-lg bg-slate-200/75 dark:bg-slate-800/90 mb-2">
            <button
              type="button"
              class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer"
              :class="
                activeTab === 'region'
                  ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              "
              @click="activeTab = 'region'">
              行政区轮廓
            </button>
            <button
              type="button"
              class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer"
              :class="
                activeTab === 'rect'
                  ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              "
              @click="activeTab = 'rect'">
              矩形框选
            </button>
            <button
              type="button"
              class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer tabular-nums"
              :class="
                activeTab === 'fav'
                  ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              "
              @click="activeTab = 'fav'">
              收藏夹 ({{ favorites.length }})
            </button>
          </div>

          <!-- Tab 1: Region Boundary Search -->
          <div v-if="activeTab === 'region'">
            <Select
              :modelValue="searchQuery"
              :options="allRegions"
              :loading="isRegionLoading"
              :error="regionLoadError"
              :disabled="isDownloading"
              placeholder="搜索省、市、区县名称或代码（如 深圳市 / 440300）"
              @update:modelValue="onRegionSelect"
              @clear="clearSelection"
              @retry="loadAddressData" />
            <p v-if="searchError" class="mt-1 text-xs text-rose-500 dark:text-rose-400">
              {{ searchError }}
            </p>
          </div>

          <!-- Tab 2: Rectangle Draw -->
          <div v-else-if="activeTab === 'rect'">
            <div class="flex items-center gap-1.5">
              <button
                type="button"
                :disabled="isDownloading"
                class="flex-1 h-10 px-3 rounded-lg text-[13.5px] font-semibold flex items-center justify-center gap-1.5 border transition-all cursor-pointer disabled:opacity-50"
                :class="
                  isDrawingRect
                    ? 'bg-blue-600 text-white border-blue-600 ring-2 ring-blue-500/25'
                    : currentMode === 'rect'
                      ? 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-300 dark:border-slate-600 hover:border-blue-400'
                      : 'bg-blue-50 dark:bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-500/30 hover:bg-blue-100/70 dark:hover:bg-blue-500/25'
                "
                @click="toggleRectDraw">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="15"
                  height="15"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round">
                  <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                </svg>
                <span>
                  {{
                    isDrawingRect
                      ? "正在地图上画框… (点击取消)"
                      : currentMode === "rect"
                        ? "重新绘制矩形"
                        : "点击在地图上绘制矩形"
                  }}
                </span>
              </button>

              <button
                v-if="currentMode === 'rect' && !isSavingFav"
                type="button"
                title="收藏当前矩形范围"
                class="h-10 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-[13px] font-medium text-slate-600 dark:text-slate-300 hover:border-blue-400 hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer transition-colors shrink-0"
                @click="openSaveFavorite">
                收藏
              </button>
            </div>

            <!-- Inline Save Favorite Input (replaces native prompt) -->
            <div
              v-if="isSavingFav && currentMode === 'rect'"
              class="mt-1.5 flex items-center gap-1.5">
              <input
                ref="favInputRef"
                v-model.trim="favDraftName"
                type="text"
                maxlength="40"
                placeholder="输入收藏名称…"
                class="flex-1 h-8 px-2.5 rounded-md bg-white dark:bg-slate-800 border border-blue-400 dark:border-blue-500 text-sm text-slate-800 dark:text-slate-100 outline-none"
                @keyup.enter="confirmSaveRange"
                @keyup.esc="isSavingFav = false" />
              <button
                type="button"
                class="h-8 px-3 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                @click="confirmSaveRange">
                保存
              </button>
              <button
                type="button"
                class="h-8 px-2.5 rounded-md bg-slate-200/80 dark:bg-slate-700 text-slate-600 dark:text-slate-300 text-xs cursor-pointer"
                @click="isSavingFav = false">
                取消
              </button>
            </div>
            <p
              v-else
              class="mt-1 text-xs text-slate-500 dark:text-slate-400">
              {{
                currentMode === "rect"
                  ? "提示：可直接拖拽地图上矩形的四个角点微调范围"
                  : "提示：点击上方按钮后，在地图上单击起点与对角点完成框选"
              }}
            </p>
          </div>

          <!-- Tab 3: Saved Favorites -->
          <div v-else>
            <div
              v-if="favorites.length === 0"
              class="h-10 px-2 flex items-center justify-between text-[13px] text-slate-400 dark:text-slate-500">
              <span>暂无收藏的矩形研究区</span>
              <button
                v-if="currentMode === 'rect'"
                type="button"
                class="text-blue-600 dark:text-blue-400 font-medium hover:underline cursor-pointer"
                @click="
                  activeTab = 'rect';
                  openSaveFavorite();
                ">
                ＋ 收藏当前矩形
              </button>
            </div>
            <div
              v-else
              class="max-h-28 overflow-y-auto custom-scrollbar divide-y divide-slate-200/60 dark:divide-slate-700/60 rounded-lg border border-slate-200/80 dark:border-slate-700/80 bg-white dark:bg-slate-800/80">
              <div
                v-for="f in favorites"
                :key="f.name"
                class="flex items-center justify-between px-2.5 py-2 text-[13px] hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors">
                <button
                  type="button"
                  class="flex-1 text-left truncate font-medium text-slate-700 dark:text-slate-200 hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer"
                  @click="restoreRange(f)">
                  {{ f.name }}
                  <span class="ml-1.5 text-xs text-slate-400 dark:text-slate-500 font-normal">
                    Z{{ f.zoom }} · {{ shortMapName(f.source) }}
                  </span>
                </button>
                <button
                  type="button"
                  title="移除此收藏"
                  class="ml-2 px-1.5 py-0.5 rounded text-xs text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:text-rose-400 dark:hover:bg-rose-500/15 cursor-pointer"
                  @click="storeRanges(favorites.filter((item) => item.name !== f.name))">
                  移除
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- Section 2: 底图图源 (2-Column Grid, Zero Truncation) -->
        <section
          class="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/35 p-2.5">
          <div class="flex items-center justify-between mb-2">
            <span class="text-sm font-semibold text-slate-800 dark:text-slate-100">
              2. 底图图源
            </span>
            <span class="text-xs text-slate-400 dark:text-slate-500">
              绿点含独立路网注记
            </span>
          </div>

          <div class="grid grid-cols-2 gap-1.5">
            <button
              v-for="option in baseMapOptions"
              :key="option.id"
              type="button"
              :disabled="isDownloading"
              class="h-8 px-2.5 text-[13px] font-medium rounded-lg border flex items-center justify-between gap-1 transition-all cursor-pointer disabled:opacity-50"
              :class="
                option.id === currentBaseMap
                  ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                  : 'bg-white dark:bg-slate-800/90 text-slate-700 dark:text-slate-200 border-slate-200/90 dark:border-slate-700 hover:border-blue-400 dark:hover:border-blue-500'
              "
              @click="setBaseMap(option.id)">
              <span class="truncate">{{ option.name }}</span>
              <span
                v-if="option.hasLabels"
                class="w-1.5 h-1.5 rounded-full shrink-0"
                :class="
                  option.id === currentBaseMap
                    ? 'bg-white/90'
                    : 'bg-emerald-500 dark:bg-emerald-400'
                "></span>
            </button>
          </div>

          <!-- Tianditu Key Box (Only when Tianditu selected) -->
          <div
            v-if="currentBaseMap === 'tianditu'"
            class="mt-2 pt-2 border-t border-slate-200/70 dark:border-slate-700/70 space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5">
                <span class="text-xs font-medium text-slate-600 dark:text-slate-300">
                  天地图浏览器密钥 (tk)
                </span>
                <button
                  type="button"
                  title="查看天地图密钥申请方式与注意事项"
                  class="w-4 h-4 rounded-full bg-slate-200/90 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-100 hover:text-blue-600 dark:hover:bg-blue-500/25 dark:hover:text-blue-300 text-[11px] font-bold inline-flex items-center justify-center cursor-pointer transition-colors"
                  @click="showTdtGuide = !showTdtGuide">
                  ?
                </button>
              </div>
              <span
                v-if="session && tiandituProxyReady"
                class="text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
                ✓ 已复用本地密钥
              </span>
              <label
                v-else
                class="inline-flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400 cursor-pointer">
                <input
                  type="checkbox"
                  v-model="rememberKey"
                  class="rounded border-slate-300 accent-blue-600 cursor-pointer" />
                <span>记住密钥</span>
              </label>
            </div>

            <!-- Collapsible Tianditu Key Guide -->
            <div
              v-if="showTdtGuide"
              class="p-2.5 rounded-lg bg-blue-50/80 dark:bg-slate-800 border border-blue-200/80 dark:border-slate-700 text-xs text-slate-600 dark:text-slate-300 space-y-1 leading-relaxed select-text">
              <div class="flex items-center justify-between">
                <strong class="text-slate-800 dark:text-slate-100">天地图密钥 (tk) 申请说明</strong>
                <button
                  type="button"
                  class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer"
                  @click="showTdtGuide = false">
                  收起
                </button>
              </div>
              <p>
                1. 前往
                <a
                  href="https://console.tianditu.gov.cn/api/key"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text-blue-600 dark:text-blue-400 font-medium underline hover:no-underline">
                  天地图控制台 (console.tianditu.gov.cn) ↗
                </a>
                免费注册并点击「创建新应用」。
              </p>
              <p>
                2. <strong>网页端使用</strong>请选「<strong>浏览器端</strong>」类型，域名白名单留空（或填 <code class="px-1 rounded bg-white/80 dark:bg-slate-900">shawnhan45.github.io</code>）。
              </p>
              <p>
                3. <strong>本地下载器</strong>请选「<strong>服务端</strong>」类型；从本地版打开网页时会自动复用该密钥预览，无需重复填写。
              </p>
            </div>

            <div v-if="!(session && tiandituProxyReady)" class="relative flex items-center">
              <input
                :value="tiandituKeyDraft"
                :type="showTiandituKey ? 'text' : 'password'"
                placeholder="粘贴天地图浏览器端 tk 密钥…"
                class="w-full h-9 pl-2.5 pr-14 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:border-blue-500 outline-none text-sm text-slate-800 dark:text-slate-100 placeholder-slate-400"
                @input="onTiandituKeyInput"
                @blur="commitTiandituKey"
                @keyup.enter="commitTiandituKey" />
              <button
                type="button"
                class="absolute right-2 px-1.5 py-0.5 rounded text-xs text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
                @click="showTiandituKey = !showTiandituKey">
                {{ showTiandituKey ? "隐藏" : "显示" }}
              </button>
            </div>
            <p
              v-if="keyStorageError"
              class="text-xs text-amber-600 dark:text-amber-400">
              {{ keyStorageError }}
            </p>
          </div>
        </section>

        <!-- Section 3: 级别与导出参数 (Zero Layout Shift) -->
        <section
          class="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/35 p-2.5 space-y-2.5">
          <!-- Zoom Slider + Map Zoom Sync -->
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-sm font-semibold text-slate-800 dark:text-slate-100">
                3. 导出级别 (Zoom)
              </span>
              <div class="flex items-center gap-1.5">
                <button
                  type="button"
                  title="将导出级别同步为当前地图浏览缩放级别"
                  :disabled="isDownloading || clampedMapZoom === zoomLevel"
                  class="px-2 py-0.5 rounded text-xs font-medium border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-500 dark:text-slate-400 hover:text-blue-600 hover:border-blue-300 dark:hover:text-blue-300 cursor-pointer transition-colors disabled:opacity-45 disabled:cursor-default tabular-nums"
                  @click="syncZoomFromMap">
                  视图 Z{{ mapZoom }} ↻
                </button>
                <span
                  class="text-[13px] font-bold text-blue-600 bg-blue-50 border border-blue-200/70 px-2 py-0.5 rounded-md dark:bg-blue-500/15 dark:text-blue-300 dark:border-blue-500/30 tabular-nums">
                  Z{{ zoomLevel }} · {{ zoomScaleLabel }}
                </span>
              </div>
            </div>

            <input
              type="range"
              min="6"
              max="18"
              :disabled="isDownloading"
              v-model.number="zoomLevel"
              class="sat-range w-full bg-slate-200 dark:bg-slate-700 cursor-pointer" />

            <div
              class="flex justify-between mt-1 text-[11px] text-slate-400 dark:text-slate-500 tabular-nums">
              <span>6 国家级</span>
              <span>10 省市级</span>
              <span>14 区县级</span>
              <span>18 街道级</span>
            </div>
          </div>

          <!-- Layer Content (Always mounted -> Zero Layout Shift!) -->
          <div>
            <div class="flex items-center justify-between mb-1">
              <span class="text-xs font-medium text-slate-600 dark:text-slate-400">
                图层内容
              </span>
              <span
                v-if="!activeLabels"
                class="text-xs text-slate-400 dark:text-slate-500">
                当前底图无独立注记层
              </span>
            </div>
            <div
              class="grid grid-cols-3 gap-1 p-0.5 rounded-lg bg-slate-200/75 dark:bg-slate-800/90">
              <button
                type="button"
                :disabled="isDownloading || !activeLabels"
                title="叠加卫星底图与透明道路地名注记"
                class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                :class="
                  effectiveMode === 'both'
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                "
                @click="mode = 'both'">
                影像＋路网
              </button>
              <button
                type="button"
                :disabled="isDownloading"
                title="仅导出无文字底图影像"
                class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer disabled:opacity-40"
                :class="
                  effectiveMode === 'base'
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                "
                @click="mode = 'base'">
                纯卫星影像
              </button>
              <button
                type="button"
                :disabled="isDownloading || !activeLabels"
                title="仅导出透明底道路与地名注记图层"
                class="h-8 rounded-md text-[13px] font-medium transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                :class="
                  effectiveMode === 'labels'
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                "
                @click="mode = 'labels'">
                仅透明注记
              </button>
            </div>
          </div>

          <!-- Format & GCJ-02 Rectification on Single Compact Row -->
          <div class="flex items-center justify-between gap-2 pt-0.5">
            <div
              class="inline-grid grid-cols-2 gap-0.5 p-0.5 rounded-lg bg-slate-200/75 dark:bg-slate-800/90 shrink-0">
              <button
                type="button"
                :disabled="isDownloading"
                title="含 WGS84 空间参考，可直接拖入 ArcGIS / QGIS"
                class="h-8 px-3 rounded-md text-[13px] font-medium transition-all cursor-pointer"
                :class="
                  fileFormat === 'tif'
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                "
                @click="fileFormat = 'tif'">
                GeoTIFF
              </button>
              <button
                type="button"
                :disabled="isDownloading"
                title="普通无坐标 PNG 图片"
                class="h-8 px-3 rounded-md text-[13px] font-medium transition-all cursor-pointer"
                :class="
                  fileFormat === 'png'
                    ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                "
                @click="fileFormat = 'png'">
                PNG
              </button>
            </div>

            <label
              title="将中国大陆 GCJ-02 火星坐标图源近似纠偏为 WGS84 地理坐标（GeoTIFF 或本地任务生效）"
              class="flex items-center gap-1.5 text-[13px] select-none"
              :class="
                fileFormat === 'tif' || localSupported
                  ? 'text-slate-700 dark:text-slate-200 cursor-pointer'
                  : 'text-slate-400 dark:text-slate-500 opacity-60 cursor-not-allowed'
              ">
              <input
                type="checkbox"
                v-model="correctGcj"
                :disabled="isDownloading || (fileFormat !== 'tif' && !localSupported)"
                class="w-3.5 h-3.5 rounded border-slate-300 accent-blue-600 cursor-pointer" />
              <span class="font-medium">GCJ-02 纠偏</span>
            </label>
          </div>
        </section>
      </div>

      <!-- Sticky Action Footer -->
      <footer
        class="shrink-0 px-3.5 py-2.5 bg-white dark:bg-slate-900 border-t border-slate-200/80 dark:border-slate-800 space-y-2">
        <!-- Live Telemetry / Warning Pill -->
        <div
          class="px-2.5 py-1.5 rounded-lg border text-xs leading-snug tabular-nums flex items-start gap-1.5"
          :class="
            tileCount > 1000 || oversized
              ? 'bg-amber-50/90 text-amber-800 border-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/30'
              : tileCount > 0
                ? 'bg-blue-50/70 text-slate-700 border-blue-200/70 dark:bg-blue-500/10 dark:text-slate-200 dark:border-blue-500/25'
                : 'bg-slate-50 text-slate-500 border-slate-200/80 dark:bg-slate-800/60 dark:text-slate-400 dark:border-slate-700/70'
          ">
          <span v-if="tileCount > 1000 || oversized" class="shrink-0">⚠️</span>
          <span class="flex-1">
            <template v-if="tileCount === 0">
              {{ statusText || "请搜索行政区或在地图上框选矩形…" }}
            </template>
            <template v-else-if="tileCount > 1000 || oversized">
              共 <strong>{{ tileCount }}</strong> 瓦片 ({{ pixelSizeText }})。{{
                oversized
                  ? "已超网页画布上限，请点击「导出本地任务」交由本地下载器处理。"
                  : "瓦片较多，如遇卡顿可改用本地下载器。"
              }}
              <a
                v-if="!session && oversized"
                :href="releaseDownloadUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="ml-1 inline-flex items-center font-semibold text-emerald-700 dark:text-emerald-300 underline hover:no-underline">
                下载本地版 (.exe) ↗
              </a>
            </template>
            <template v-else>
              {{ estimate }}
            </template>
          </span>
        </div>

        <!-- Local Downloader Loopback Mode Buttons -->
        <template v-if="session">
          <button
            type="button"
            :disabled="!localSupported || isDownloading || sending"
            class="w-full h-10 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold shadow-sm shadow-blue-500/20 disabled:bg-slate-200 disabled:text-slate-400 disabled:shadow-none dark:disabled:bg-slate-800 dark:disabled:text-slate-500 cursor-pointer disabled:cursor-not-allowed transition-all active:scale-[0.99]"
            @click="exportLocalTask">
            {{ sending ? "正在发送至本地下载器…" : "发送到本地下载器 (GeoTIFF)" }}
          </button>
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="text-slate-400 dark:text-slate-500 truncate">
              {{
                !localSupported
                  ? "请搜索行政区或在地图上框选矩形"
                  : statusText || "支持全图源、行政区裁剪、CGCS2000 投影与分幅续传"
              }}
            </span>
            <button
              v-if="currentMode && !oversized"
              type="button"
              :disabled="
                sending ||
                isDownloading ||
                (currentBaseMap === 'tianditu' && !hasTiandituAccess)
              "
              class="shrink-0 font-medium text-blue-600 dark:text-blue-400 hover:underline disabled:opacity-40 cursor-pointer"
              @click="startDownload">
              {{ isDownloading ? `${downloadProgress}%` : "浏览器直下" }}
            </button>
          </div>
        </template>

        <!-- Standalone Web / GitHub Pages Mode Buttons (Show local export only when oversized) -->
        <template v-else>
          <div class="flex items-center gap-2">
            <button
              type="button"
              :disabled="
                sending ||
                !currentMode ||
                oversized ||
                isDownloading ||
                (currentBaseMap === 'tianditu' && !hasTiandituAccess)
              "
              class="flex-1 h-10 px-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold shadow-sm shadow-blue-500/20 disabled:bg-slate-200 disabled:text-slate-400 disabled:shadow-none dark:disabled:bg-slate-800 dark:disabled:text-slate-500 cursor-pointer disabled:cursor-not-allowed transition-all active:scale-[0.99]"
              @click="startDownload">
              {{
                isDownloading
                  ? `下载拼接中 ${downloadProgress}%`
                  : oversized
                    ? "超出网页上限"
                    : `浏览器下载 (${fileFormat === "tif" ? "GeoTIFF" : "PNG"})`
              }}
            </button>

            <button
              v-if="oversized"
              type="button"
              :disabled="isDownloading || !localSupported"
              title="导出 .satjob.json 任务文件，使用 Windows 本地下载器 (.exe) 支持全图源、行政区裁剪、超大图分幅与 CGCS2000 投影"
              class="h-10 px-3.5 shrink-0 rounded-xl border font-bold text-[13px] transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed bg-emerald-600 hover:bg-emerald-700 text-white border-emerald-600 shadow-sm shadow-emerald-500/20"
              @click="exportLocalTask">
              导出本地任务
            </button>
          </div>

          <div
            v-if="isDownloading"
            class="h-1.5 w-full bg-slate-200 rounded-full overflow-hidden dark:bg-slate-800">
            <div
              class="h-full bg-blue-600 dark:bg-blue-500 transition-all duration-200 ease-out"
              :style="{ width: downloadProgress + '%' }"></div>
          </div>

          <p
            v-if="tileCount > 0 && statusText"
            class="text-center text-xs text-slate-500 dark:text-slate-400 truncate">
            {{ statusText }}
          </p>
        </template>
      </footer>
    </aside>

    <!-- Map Canvas -->
    <div
      id="map"
      ref="mapContainer"
      class="flex-1 h-full z-0 bg-slate-900"></div>
  </div>
</template>

<script setup lang="ts">
  import { onMounted, onBeforeUnmount, ref, shallowRef, computed, watch, nextTick } from "vue";
  import Select from "./components/Select.vue";
  import L from "leaflet";
  import "leaflet/dist/leaflet.css";
  import "@geoman-io/leaflet-geoman-free";
  import "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css";

  type DownloadMode = "rect" | "polygon" | null;
  type SelectionTab = "region" | "rect" | "fav";
  type BaseMapId =
    | "esri_light_gray"
    | "esri_dark_gray"
    | "esri_hill_shade"
    | "esri_imagery_firefly"
    | "esri_imagery"
    | "gaode_vector"
    | "tianditu"
    | "google_satellite";

  interface TileCoord {
    x: number;
    y: number;
  }

  interface Point {
    x: number;
    y: number;
  }

  interface GeoJSONResult {
    type: "Polygon" | "MultiPolygon";
    coordinates: any[];
  }

  interface RegionItem {
    adcode: number;
    name: string;
    center: [number, number];
    centroid: [number, number];
    level: string;
    bbox: [number, number, number, number];
    childrenNum?: number;
    parent?: {
      adcode: number | null;
    };
    subFeatureIndex?: number;
    acroutes?: number[];
    pinyin?: string[];
  }

  interface BaseMapOption {
    id: BaseMapId;
    name: string;
    shortName: string;
    url: string;
    hasLabels?: boolean;
  }

  interface RectAnchor {
    sw: [number, number];
    ne: [number, number];
    isGcj: boolean;
  }

  const releaseDownloadUrl =
    "https://github.com/shawnhan45/sat-hunter/releases/latest";

  const session =
    location.hostname === "127.0.0.1"
      ? new URLSearchParams(location.hash.slice(1)).get("sat")
      : null;

  const tiandituProxyReady = ref(false);
  const showTdtGuide = ref(false);
  const sidebarCollapsed = ref(false);
  const activeTab = ref<SelectionTab>(session ? "rect" : "region");

  const mapContainer = ref<HTMLElement | null>(null);
  const map = shallowRef<L.Map | null>(null);
  const cityLayer = shallowRef<L.Layer | null>(null);
  const rectLayer = shallowRef<L.Rectangle | null>(null);
  const rectAnchor = ref<RectAnchor | null>(null);
  const baseMapLayer = shallowRef<L.TileLayer | null>(null);
  const labelLayer = shallowRef<L.TileLayer | null>(null);

  const searchQuery = ref<number>();
  const allRegions = ref<RegionItem[]>([]);
  const isRegionLoading = ref(false);
  const regionLoadError = ref("");
  const searchError = ref("");

  const zoomLevel = ref(13);
  const mapZoom = ref(10);
  const currentMode = ref<DownloadMode>(null);
  const isDrawingRect = ref(false);
  const cityGeoJSON = ref<GeoJSONResult | null>(null);
  const tileCount = ref(0);
  const tilesSpanX = ref(0);
  const tilesSpanY = ref(0);
  const isDownloading = ref(false);
  const downloadProgress = ref(0);
  const statusText = ref("请搜索行政区或在地图上框选矩形…");
  const currentBaseMap = ref<BaseMapId>("gaode_vector");
  const isDark = ref(false);

  watch(sidebarCollapsed, () => {
    setTimeout(() => {
      map.value?.invalidateSize();
    }, 60);
  });

  const updateThemeState = (dark: boolean) => {
    isDark.value = dark;
    if (dark) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  };

  const toggleDark = () => {
    const newState = !isDark.value;
    updateThemeState(newState);
    try {
      localStorage.setItem("theme", newState ? "dark" : "light");
    } catch {
      /* Storage may be blocked */
    }
  };

  // Tianditu key state with smooth debounced apply
  const keyStorageName = "sat-hunter:tianditu-browser-key";
  let savedKey = "";
  try {
    savedKey = localStorage.getItem(keyStorageName) || "";
  } catch {
    /* Storage can be disabled */
  }
  const tiandituKey = ref(savedKey);
  const tiandituKeyDraft = ref(savedKey);
  const showTiandituKey = ref(false);
  const rememberKey = ref(Boolean(savedKey));
  const keyStorageError = ref("");
  let keyDebounceTimer: ReturnType<typeof setTimeout> | null = null;

  function onTiandituKeyInput(e: Event) {
    const val = (e.target as HTMLInputElement).value.trim();
    tiandituKeyDraft.value = val;
    if (keyDebounceTimer) clearTimeout(keyDebounceTimer);
    keyDebounceTimer = setTimeout(() => {
      tiandituKey.value = val;
    }, 400);
  }

  function commitTiandituKey() {
    if (keyDebounceTimer) {
      clearTimeout(keyDebounceTimer);
      keyDebounceTimer = null;
    }
    tiandituKey.value = tiandituKeyDraft.value.trim();
  }

  onBeforeUnmount(() => {
    if (keyDebounceTimer) clearTimeout(keyDebounceTimer);
  });

  watch([rememberKey, tiandituKey], ([remember, key]) => {
    try {
      if (remember && key) localStorage.setItem(keyStorageName, key);
      else localStorage.removeItem(keyStorageName);
      keyStorageError.value = "";
    } catch {
      keyStorageError.value = "浏览器未允许保存密钥，可在站点设置中检查存储权限。";
    }
  });

  const hasTiandituAccess = computed(
    () => Boolean(tiandituKey.value) || Boolean(session && tiandituProxyReady.value),
  );

  const googleTiles = "https://mt0.google.com/vt?hl=zh-CN&x={x}&y={y}&z={z}&lyrs=";
  function tiandituTiles(layer: "img" | "cia") {
    if (session && tiandituProxyReady.value) {
      return `/api/tdt/${layer}/{z}/{y}/{x}?sat=${encodeURIComponent(session)}`;
    }
    return (
      "https://t0.tianditu.gov.cn/" +
      layer +
      "_w/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&STYLE=default&TILEMATRIXSET=w&FORMAT=tiles&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&LAYER=" +
      layer +
      "&tk=" +
      encodeURIComponent(tiandituKey.value)
    );
  }

  const baseMapOptions: BaseMapOption[] = [
    {
      id: "gaode_vector",
      name: "高德 卫星影像",
      shortName: "高德",
      url: "https://webst01.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}",
      hasLabels: true,
    },
    {
      id: "tianditu",
      name: "天地图 卫星影像",
      shortName: "天地图",
      get url() {
        return tiandituTiles("img");
      },
      hasLabels: true,
    },
    {
      id: "google_satellite",
      name: "Google 卫星影像",
      shortName: "Google",
      url: googleTiles + "s",
      hasLabels: true,
    },
    {
      id: "esri_imagery",
      name: "ESRI 卫星影像",
      shortName: "ESRI",
      url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    },
    {
      id: "esri_imagery_firefly",
      name: "萤火虫影像混合图",
      shortName: "萤火虫",
      url: "https://fly.maptiles.arcgis.com/arcgis/rest/services/World_Imagery_Firefly/MapServer/tile/{z}/{y}/{x}",
    },
    {
      id: "esri_hill_shade",
      name: "地形山体阴影图",
      shortName: "地形",
      url: "https://server.arcgisonline.com/arcgis/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}",
    },
    {
      id: "esri_light_gray",
      name: "浅色简约灰底图",
      shortName: "浅灰",
      url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    },
    {
      id: "esri_dark_gray",
      name: "暗色简约灰底图",
      shortName: "暗灰",
      url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    },
  ];

  function shortMapName(id: BaseMapId) {
    return baseMapOptions.find((item) => item.id === id)?.shortName || id;
  }

  const selectedData = computed(() =>
    allRegions.value.find((op) => op.adcode === searchQuery.value),
  );

  const selectionBadgeText = computed(() => {
    if (currentMode.value === "rect") return "矩形框选已就绪";
    if (currentMode.value === "polygon") {
      return `区域 · ${selectedData.value?.name || "加载中"}`;
    }
    return "未选择范围";
  });

  const clampedMapZoom = computed(() =>
    Math.min(18, Math.max(6, Math.round(mapZoom.value))),
  );

  const zoomScaleLabel = computed(() => {
    const z = zoomLevel.value;
    if (z <= 7) return "国家级";
    if (z <= 11) return "省市级";
    if (z <= 15) return "区县级";
    return "街道级";
  });

  function syncZoomFromMap() {
    zoomLevel.value = clampedMapZoom.value;
  }

  watch(zoomLevel, () => updateEstimate());

  function convertPointGcj(point: L.LatLng, toGaode: boolean): L.LatLng {
    if (point.lng < 72 || point.lng > 138 || point.lat < 0.8 || point.lat > 56) {
      return point;
    }
    let result = point;
    for (let i = 0; i < (toGaode ? 1 : 4); i++) {
      const delta = gcjOffset(result.lng, result.lat);
      const sign = toGaode ? 1 : -1;
      result = L.latLng(point.lat + sign * delta.lat, point.lng + sign * delta.lon);
    }
    return result;
  }

  function recordRectAnchor(layer: L.Rectangle) {
    const b = layer.getBounds();
    const sw = b.getSouthWest();
    const ne = b.getNorthEast();
    rectAnchor.value = {
      sw: [sw.lat, sw.lng],
      ne: [ne.lat, ne.lng],
      isGcj: currentBaseMap.value === "gaode_vector",
    };
  }

  const setBaseMap = (id: BaseMapId, force = false) => {
    if (!map.value) return;
    if (!force && currentBaseMap.value === id && baseMapLayer.value) return;
    const toGaode = id === "gaode_vector";
    if (rectLayer.value && rectAnchor.value) {
      const anchor = rectAnchor.value;
      const rawSw = L.latLng(anchor.sw[0], anchor.sw[1]);
      const rawNe = L.latLng(anchor.ne[0], anchor.ne[1]);
      const nextBounds =
        toGaode === anchor.isGcj
          ? L.latLngBounds(rawSw, rawNe)
          : L.latLngBounds(
              convertPointGcj(rawSw, toGaode),
              convertPointGcj(rawNe, toGaode),
            );
      rectLayer.value.setBounds(nextBounds);
    }
    currentBaseMap.value = id;
    updateEstimate();

    if (baseMapLayer.value) {
      map.value.removeLayer(baseMapLayer.value);
      baseMapLayer.value = null;
    }
    if (labelLayer.value) {
      map.value.removeLayer(labelLayer.value);
      labelLayer.value = null;
    }
    const config = baseMapOptions.find((item) => item.id === id);
    if (!config || (id === "tianditu" && !hasTiandituAccess.value)) return;
    const layer = L.tileLayer(config.url, {
      maxZoom: 19,
      crossOrigin: "anonymous",
    });
    layer.addTo(map.value);
    baseMapLayer.value = layer;
    refreshLabels();
  };

  const fileFormat = ref<"tif" | "png">("tif");
  const correctGcj = ref(true);
  watch(currentBaseMap, (id) => {
    correctGcj.value = id === "gaode_vector";
  });

  const mode = ref<"both" | "base" | "labels">("both");
  const labelsUrl =
    "https://webst01.is.autonavi.com/appmaptile?style=8&lang=zh_cn&size=1&scale=1&x={x}&y={y}&z={z}";
  const activeLabels = computed(() => {
    switch (currentBaseMap.value) {
      case "gaode_vector":
        return labelsUrl;
      case "google_satellite":
        return googleTiles + "h";
      case "tianditu":
        return tiandituTiles("cia");
      default:
        return "";
    }
  });

  const effectiveMode = computed(() =>
    activeLabels.value ? mode.value : "base",
  );

  watch(tiandituKey, () => {
    if (currentBaseMap.value === "tianditu") setBaseMap("tianditu", true);
  });

  function refreshLabels() {
    if (!map.value) return;
    if (labelLayer.value) map.value.removeLayer(labelLayer.value);
    labelLayer.value = null;
    if (baseMapLayer.value && activeLabels.value && mode.value !== "base") {
      labelLayer.value = L.tileLayer(activeLabels.value, {
        maxZoom: 19,
        zIndex: 2,
      }).addTo(map.value);
    }
  }
  watch(mode, refreshLabels);

  async function loadTile(template: string, x: number, y: number, z: number) {
    const url = template
      .replace("{x}", String(x))
      .replace("{y}", String(y))
      .replace("{z}", String(z));
    for (let attempt = 0; ; attempt++) {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      let denied = false;
      try {
        const response = await fetch(url, { signal: controller.signal });
        denied = [401, 403, 429].includes(response.status);
        if (!response.ok) throw new Error(String(response.status));
        return await createImageBitmap(await response.blob());
      } catch (error) {
        if (denied || attempt >= 3) throw error;
        await new Promise((resolve) => setTimeout(resolve, 1000 * 2 ** attempt));
      } finally {
        clearTimeout(timeout);
      }
    }
  }

  const loadAddressData = async () => {
    isRegionLoading.value = true;
    regionLoadError.value = "";
    try {
      const res = await fetch(
        "https://geo.datav.aliyun.com/areas_v3/bound/all.json",
      );
      if (!res.ok) {
        throw new Error(`Failed to load address data: ${res.status}`);
      }
      const ct = res.headers.get("content-type") || "";
      if (!ct.includes("application/json")) {
        throw new Error("Invalid content type for address data");
      }
      const data = await res.json();
      if (Array.isArray(data)) {
        allRegions.value = data as RegionItem[];
      } else {
        allRegions.value = [];
        regionLoadError.value = "区域数据格式不正确";
      }
    } catch (e) {
      regionLoadError.value = "行政区划目录加载失败，请检查网络";
      console.error(e);
    } finally {
      isRegionLoading.value = false;
    }
  };

  function toggleRectDraw() {
    if (!map.value) return;
    if (isDrawingRect.value) {
      map.value.pm.disableDraw();
      isDrawingRect.value = false;
    } else {
      map.value.pm.enableDraw("Rectangle");
      isDrawingRect.value = true;
    }
  }

  function clearSelection() {
    if (map.value && isDrawingRect.value) {
      map.value.pm.disableDraw();
      isDrawingRect.value = false;
    }
    searchQuery.value = undefined;
    searchError.value = "";
    isSavingFav.value = false;
    clearAllLayers(true);
    statusText.value = "已清除选区，请重新选择范围";
  }

  function convertGeoJSONToWgs(geometry: GeoJSONResult): GeoJSONResult {
    const convertRing = (ring: any[]) =>
      ring.map((coord: [number, number]) => {
        const pt = convertPointGcj(L.latLng(coord[1], coord[0]), false);
        return [pt.lng, pt.lat];
      });
    if (geometry.type === "Polygon") {
      return {
        type: "Polygon",
        coordinates: geometry.coordinates.map(convertRing),
      };
    }
    return {
      type: "MultiPolygon",
      coordinates: geometry.coordinates.map((poly: any[]) =>
        poly.map(convertRing),
      ),
    };
  }

  onMounted(() => {
    let theme: string | null = null;
    try {
      theme = localStorage.getItem("theme");
    } catch {
      /* Storage may be blocked */
    }
    const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");

    if (theme === "dark") {
      updateThemeState(true);
    } else if (theme === "light") {
      updateThemeState(false);
    } else {
      updateThemeState(mediaQuery.matches);
    }

    mediaQuery.addEventListener("change", (e) => {
      updateThemeState(e.matches);
      try {
        localStorage.removeItem("theme");
      } catch {
        /* ignore */
      }
    });

    if (!mapContainer.value) return;

    const mapInstance = L.map(mapContainer.value).setView([39.9042, 116.4074], 10);
    map.value = mapInstance;
    mapZoom.value = mapInstance.getZoom();

    mapInstance.on("zoomend", () => {
      mapZoom.value = mapInstance.getZoom();
    });

    setBaseMap(currentBaseMap.value);

    mapInstance.pm.addControls({
      position: "topleft",
      drawCircleMarker: false,
      drawMarker: false,
      drawCircle: false,
      drawPolyline: false,
      drawPolygon: false,
      drawText: false,
      drawRectangle: true,
      editMode: true,
      dragMode: false,
      cutPolygon: false,
      removalMode: true,
      rotateMode: false,
    });

    mapInstance.pm.setPathOptions({
      color: "#2563eb",
      fillColor: "#3b82f6",
      fillOpacity: 0.18,
      weight: 2,
    });

    mapInstance.pm.setLang("zh");

    mapInstance.on("pm:drawstart", () => {
      isDrawingRect.value = true;
    });

    mapInstance.on("pm:drawend", () => {
      isDrawingRect.value = false;
    });

    mapInstance.on("pm:create", (e: any) => {
      clearAllLayers(false);
      searchQuery.value = undefined;
      isSavingFav.value = false;
      activeTab.value = "rect";

      const layer = e.layer as L.Rectangle;
      rectLayer.value = layer;
      recordRectAnchor(layer);
      setMode("rect");
      statusText.value = "矩形已就绪，可拖拽角点微调范围";

      layer.on("pm:edit", () => {
        recordRectAnchor(layer);
        updateEstimate();
      });
    });

    mapInstance.on("pm:remove", (e: any) => {
      if (e.layer === rectLayer.value) {
        rectLayer.value = null;
        rectAnchor.value = null;
        isSavingFav.value = false;
        setMode(null);
      }
    });

    loadAddressData();

    if (session) {
      fetch(`/api/capabilities?sat=${encodeURIComponent(session)}`)
        .then((res) => (res.ok ? res.json() : null))
        .then((caps) => {
          if (caps && caps.tiandituProxy) {
            tiandituProxyReady.value = true;
            if (currentBaseMap.value === "tianditu") {
              setBaseMap("tianditu", true);
            }
          }
        })
        .catch(() => {
          /* ignore */
        });
    }
  });

  const clearAllLayers = (resetMode = true) => {
    if (cityLayer.value && map.value) {
      map.value.removeLayer(cityLayer.value);
      cityLayer.value = null;
    }

    if (rectLayer.value && map.value) {
      map.value.removeLayer(rectLayer.value);
      rectLayer.value = null;
    }

    rectAnchor.value = null;
    cityGeoJSON.value = null;
    if (resetMode) {
      setMode(null);
    }
  };

  const setMode = (nextMode: DownloadMode) => {
    currentMode.value = nextMode;
    updateEstimate();
  };

  const onRegionSelect = (adcode: number | string | undefined) => {
    if (adcode === undefined || adcode === "") {
      clearSelection();
      return;
    }
    const numericCode = Number(adcode);
    searchQuery.value = numericCode;
    searchError.value = "";
    const levelZoom: Record<string, number> = {
      country: 6,
      province: 10,
      city: 11,
      district: 14,
    };
    const targetZoom = levelZoom[selectedData.value?.level ?? ""];
    if (targetZoom) {
      zoomLevel.value = targetZoom;
    }
    searchLocation(numericCode);
  };

  const searchLocation = async (adcode: number) => {
    clearAllLayers(false);
    setMode("polygon");
    statusText.value = "正在获取行政区边界轮廓…";

    try {
      const endpoint = `https://geo.datav.aliyun.com/areas_v3/bound/${adcode}.json`;
      const res = await fetch(endpoint);
      if (!res.ok) {
        throw new Error(`Failed to fetch boundary: ${res.status}`);
      }
      const ct = res.headers.get("content-type") || "";
      if (!ct.includes("application/json")) {
        throw new Error("Invalid content type for boundary data");
      }
      const json = await res.json();

      let geometry: GeoJSONResult | null = null;
      if (
        json &&
        json.type === "FeatureCollection" &&
        Array.isArray(json.features)
      ) {
        const polys: any[] = [];
        json.features.forEach((f: any) => {
          if (f && f.geometry) {
            if (f.geometry.type === "Polygon") {
              polys.push(f.geometry.coordinates);
            } else if (f.geometry.type === "MultiPolygon") {
              polys.push(...f.geometry.coordinates);
            }
          }
        });
        if (polys.length > 0) {
          geometry = { type: "MultiPolygon", coordinates: polys };
        }
      } else if (
        json &&
        (json.type === "Polygon" || json.type === "MultiPolygon")
      ) {
        geometry = { type: json.type, coordinates: json.coordinates };
      }

      if (!geometry) {
        searchError.value = "该行政区暂无详细矢量边界数据";
        setMode(null);
        return;
      }

      cityGeoJSON.value = geometry;
      if (map.value && cityGeoJSON.value) {
        const layer = L.geoJSON(cityGeoJSON.value as any, {
          style: { color: "#ef4444", weight: 2, fillOpacity: 0.12 },
        }).addTo(map.value);
        cityLayer.value = layer;
        map.value.fitBounds(layer.getBounds());
        updateEstimate();
        statusText.value = `已选中：${selectedData.value?.name || adcode}`;
      }
    } catch (e) {
      searchError.value = "获取行政区轮廓失败，请检查网络连接";
      console.error(e);
      setMode(null);
    }
  };

  const longestSide = ref(0);
  const oversized = computed(
    () => tileCount.value > 1500 || longestSide.value > 16384,
  );
  const pixelSizeText = computed(
    () => `${tilesSpanX.value * 256}×${tilesSpanY.value * 256} px`,
  );
  const estimate = computed(() => {
    const layers = activeLabels.value && mode.value === "both" ? 2 : 1;
    return (
      `${tileCount.value} 瓦片 · ${tileCount.value * layers} 请求 · ` +
      `${pixelSizeText.value} · 约 ${Math.ceil(tileCount.value / 4)} MiB`
    );
  });

  const updateEstimate = () => {
    let bounds: L.LatLngBounds | null = null;

    if (currentMode.value === "rect" && rectLayer.value) {
      bounds = rectLayer.value.getBounds();
    } else if (currentMode.value === "polygon" && cityLayer.value) {
      bounds = (cityLayer.value as L.GeoJSON).getBounds();
    }

    if (!bounds) {
      tileCount.value = 0;
      tilesSpanX.value = 0;
      tilesSpanY.value = 0;
      longestSide.value = 0;
      return;
    }

    const z = zoomLevel.value;
    const nw = bounds.getNorthWest();
    const se = bounds.getSouthEast();
    const tMin = latLonToTile(nw.lat, nw.lng, z);
    const tMax = latLonToTile(se.lat, se.lng, z);

    const spanX = Math.abs(tMax.x - tMin.x) + 1;
    const spanY = Math.abs(tMax.y - tMin.y) + 1;
    tilesSpanX.value = spanX;
    tilesSpanY.value = spanY;
    tileCount.value = spanX * spanY;
    longestSide.value = 256 * Math.max(spanX, spanY);
  };

  // Approximate mainland WGS84 -> GCJ-02 transform used only for explicitly selected tiles.
  function gcjOffset(lon: number, lat: number) {
    const x = lon - 105,
      y = lat - 35,
      p = Math.PI;
    const wave = (v: number, n: number) => Math.sin(v * n * p);
    const common = ((20 * wave(x, 6) + 20 * wave(x, 2)) * 2) / 3;
    const dLat =
      -100 +
      2 * x +
      3 * y +
      0.2 * y * y +
      0.1 * x * y +
      0.2 * Math.sqrt(Math.abs(x)) +
      common +
      ((20 * wave(y, 1) +
        40 * wave(y, 1 / 3) +
        160 * wave(y, 1 / 12) +
        320 * wave(y, 1 / 30)) *
        2) /
        3;
    const dLon =
      300 +
      x +
      2 * y +
      0.1 * x * x +
      0.1 * x * y +
      0.1 * Math.sqrt(Math.abs(x)) +
      common +
      ((20 * wave(x, 1) +
        40 * wave(x, 1 / 3) +
        150 * wave(x, 1 / 12) +
        300 * wave(x, 1 / 30)) *
        2) /
        3;
    const rad = (lat * p) / 180,
      e = 0.006693421622965943,
      axis = 6378245;
    const m = 1 - e * Math.sin(rad) ** 2;
    return {
      lon: (dLon * 180 * Math.sqrt(m)) / (axis * Math.cos(rad) * p),
      lat: (dLat * 180 * m ** 1.5) / (axis * (1 - e) * p),
    };
  }

  function geoTiff(
    ctx: CanvasRenderingContext2D,
    left: number,
    top: number,
    z: number,
    correct: boolean,
  ) {
    const w = ctx.canvas.width,
      h = ctx.canvas.height,
      world = 256 * 2 ** z;
    function shift(px: number, py: number) {
      const lon = (px / world) * 360 - 180;
      const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * py) / world))) * 180) / Math.PI;
      const d = gcjOffset(lon, lat);
      const q = project(lat + d.lat, lon + d.lon, z);
      return { x: q.x - px, y: q.y - py };
    }
    let ox = left,
      oy = top,
      width = w,
      height = h;
    if (correct) {
      let xmin = Infinity,
        ymin = Infinity,
        xmax = -Infinity,
        ymax = -Infinity;
      function bound(x: number, y: number) {
        let px = left + x,
          py = top + y;
        for (let i = 0; i < 4; i++) {
          const d = shift(px, py);
          px = left + x - d.x;
          py = top + y - d.y;
        }
        xmin = Math.min(xmin, px);
        xmax = Math.max(xmax, px);
        ymin = Math.min(ymin, py);
        ymax = Math.max(ymax, py);
      }
      for (let x = 0; x < w; x += 16) {
        bound(x, 0);
        bound(x, h);
      }
      for (let y = 0; y < h; y += 16) {
        bound(0, y);
        bound(w, y);
      }
      bound(w, h);
      ox = Math.floor(xmin) - 1;
      oy = Math.floor(ymin) - 1;
      width = Math.ceil(xmax) - ox + 1;
      height = Math.ceil(ymax) - oy + 1;
    }
    const latitudeAt = (py: number) =>
      (Math.atan(Math.sinh(Math.PI * (1 - (2 * py) / world))) * 180) / Math.PI;
    const west = (ox * 360) / world - 180;
    const north = latitudeAt(oy);
    const degreesX = 360 / world;
    const degreesY = (north - latitudeAt(oy + height)) / height;
    function sourceWorldY(outputRow: number) {
      const lat = ((north - (outputRow + 0.5) * degreesY) * Math.PI) / 180;
      return ((1 - Math.asinh(Math.tan(lat)) / Math.PI) * world) / 2;
    }
    const tags = 14,
      extras = 8 + 2 + tags * 12 + 4,
      bits = extras,
      scale = bits + 8;
    const tie = scale + 24,
      keys = tie + 48,
      raster = keys + 32;
    const header = new ArrayBuffer(raster),
      v = new DataView(header);
    const u16 = (p: number, n: number) => v.setUint16(p, n, true);
    const u32 = (p: number, n: number) => v.setUint32(p, n, true);
    const dbl = (p: number, n: number) => v.setFloat64(p, n, true);
    u16(0, 0x4949);
    u16(2, 42);
    u32(4, 8);
    u16(8, tags);
    let pos = 10;
    function tag(id: number, type: number, count: number, value: number) {
      u16(pos, id);
      u16(pos + 2, type);
      u32(pos + 4, count);
      if (type === 3 && count === 1) u16(pos + 8, value);
      else u32(pos + 8, value);
      pos += 12;
    }
    tag(256, 4, 1, width);
    tag(257, 4, 1, height);
    tag(258, 3, 4, bits);
    tag(259, 3, 1, 1);
    tag(262, 3, 1, 2);
    tag(273, 4, 1, raster);
    tag(277, 3, 1, 4);
    tag(278, 4, 1, height);
    tag(279, 4, 1, width * height * 4);
    tag(284, 3, 1, 1);
    tag(338, 3, 1, 2);
    tag(33550, 12, 3, scale);
    tag(33922, 12, 6, tie);
    tag(34735, 3, 16, keys);
    [8, 8, 8, 8].forEach((n, i) => u16(bits + 2 * i, n));
    dbl(scale, degreesX);
    dbl(scale + 8, degreesY);
    dbl(tie + 24, west);
    dbl(tie + 32, north);
    [1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326].forEach((n, i) =>
      u16(keys + i * 2, n),
    );
    const parts: BlobPart[] = [header];
    for (let y = 0; y < height; y += 64) {
      const rows = Math.min(64, height - y);
      const block = new Uint8Array(width * rows * 4);
      for (let r = 0; r < rows; r++) {
        const py = sourceWorldY(y + r);
        if (!correct) {
          const sourceRow = Math.min(h - 1, Math.max(0, Math.floor(py - top)));
          block.set(ctx.getImageData(0, sourceRow, w, 1).data, r * width * 4);
          continue;
        }
        const nodes = [];
        for (let x = 0; x < width + 16; x += 16) nodes.push(shift(ox + x + 0.5, py));
        const ys = nodes.map((d) => Math.floor(py + d.y - top));
        const lo = Math.max(0, Math.min(...ys) - 1),
          hi = Math.min(h - 1, Math.max(...ys) + 1);
        if (hi < lo) continue;
        const source = ctx.getImageData(0, lo, w, hi - lo + 1).data;
        for (let x = 0; x < width; x++) {
          const a = nodes[x >> 4]!,
            b = nodes[(x >> 4) + 1]!,
            f = (x % 16) / 16;
          const sx = Math.floor(ox + x + 0.5 + a.x + (b.x - a.x) * f - left);
          const sy = Math.floor(py + a.y + (b.y - a.y) * f - top);
          if (sx < 0 || sx >= w || sy < lo || sy > hi) continue;
          const idx = ((sy - lo) * w + sx) * 4;
          block.set(source.subarray(idx, idx + 4), (r * width + x) * 4);
        }
      }
      parts.push(block.buffer);
    }
    return new Blob(parts, { type: "image/tiff" });
  }

  // Favorites management (Inline UI instead of window.prompt)
  const savedKeyName = "sat-ranges-v1";
  type Favorite = {
    name: string;
    bounds: [number, number, number, number];
    zoom: number;
    source: BaseMapId;
  };
  const favorites = ref<Favorite[]>([]);
  try {
    favorites.value = JSON.parse(localStorage.getItem(savedKeyName) || "[]");
  } catch {
    /* ignore */
  }

  const isSavingFav = ref(false);
  const favDraftName = ref("");
  const favInputRef = ref<HTMLInputElement | null>(null);

  function openSaveFavorite() {
    if (!rectLayer.value) return;
    favDraftName.value = `研究区 ${favorites.value.length + 1}`;
    isSavingFav.value = true;
    nextTick(() => {
      favInputRef.value?.focus();
      favInputRef.value?.select();
    });
  }

  function confirmSaveRange() {
    if (!rectLayer.value) return;
    const name = favDraftName.value.trim();
    if (!name) return;
    const b = rectLayer.value.getBounds();
    const item: Favorite = {
      name,
      bounds: [b.getSouth(), b.getWest(), b.getNorth(), b.getEast()],
      zoom: zoomLevel.value,
      source: currentBaseMap.value,
    };
    storeRanges([item, ...favorites.value.filter((f) => f.name !== name)]);
    isSavingFav.value = false;
    statusText.value = `已收藏范围：${name}`;
  }

  function storeRanges(items: Favorite[]) {
    favorites.value = items;
    try {
      localStorage.setItem(savedKeyName, JSON.stringify(items));
    } catch {
      statusText.value = "浏览器未允许保存收藏";
    }
  }

  function restoreRange(f: Favorite) {
    if (!map.value) return;
    clearAllLayers(false);
    searchQuery.value = undefined;
    setBaseMap(f.source);
    zoomLevel.value = f.zoom;
    const [s, w, n, e] = f.bounds;
    const rect = L.rectangle([
      [s, w],
      [n, e],
    ]).addTo(map.value);
    rectLayer.value = rect;
    recordRectAnchor(rect);
    rect.on("pm:edit", () => {
      recordRectAnchor(rect);
      updateEstimate();
    });
    setMode("rect");
    map.value.fitBounds(rect.getBounds());
    statusText.value = `已恢复收藏：${f.name}`;
  }

  const localSupported = computed(() => Boolean(currentMode.value));

  const sending = ref(false);
  async function exportLocalTask() {
    commitTiandituKey();
    let bounds: L.LatLngBounds | null = null;
    if (currentMode.value === "rect" && rectLayer.value) {
      bounds = rectLayer.value.getBounds();
    } else if (currentMode.value === "polygon" && cityLayer.value && cityGeoJSON.value) {
      bounds = (cityLayer.value as L.GeoJSON).getBounds();
    }
    if (!bounds) return;

    const center = bounds.getCenter();
    const rectify =
      correctGcj.value &&
      center.lng >= 72 &&
      center.lng <= 138 &&
      center.lat >= 0.8 &&
      center.lat <= 56;

    const task: Record<string, any> = {
      version: 1,
      selection: currentMode.value === "polygon" ? "polygon" : "rectangle",
      provider: currentBaseMap.value,
      mode: effectiveMode.value,
      zoom: zoomLevel.value,
      bounds: [
        bounds.getWest(),
        bounds.getSouth(),
        bounds.getEast(),
        bounds.getNorth(),
      ],
      correctGcj: rectify,
    };

    if (currentMode.value === "polygon" && cityGeoJSON.value) {
      task.outline = rectify
        ? convertGeoJSONToWgs(cityGeoJSON.value)
        : cityGeoJSON.value;
      if (selectedData.value?.name) {
        task.name = selectedData.value.name;
      }
      if (rectify) {
        const pad = 0.004;
        task.bounds = [
          Math.max(-180, bounds.getWest() - pad),
          Math.max(-85, bounds.getSouth() - pad),
          Math.min(180, bounds.getEast() + pad),
          Math.min(85, bounds.getNorth() + pad),
        ];
      }
    }

    if (session) {
      if (sending.value) return;
      sending.value = true;
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15000);
      try {
        const response = await fetch("/api/selection", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Sat-Session": session,
          },
          body: JSON.stringify(task),
          signal: controller.signal,
        });
        if (response.status === 204) {
          statusText.value = "已送达，请在下载器确认保存位置和坐标系";
        } else if (response.status === 409) {
          statusText.value = "下载器正忙，请完成当前操作后重试";
        } else if (response.status === 400) {
          statusText.value = "选区无效，请重新框选";
        } else if (response.status === 500) {
          statusText.value = "本地保存失败，请查看下载器提示";
        } else {
          statusText.value = "连接已失效，请从下载器重新打开地图";
        }
      } catch {
        statusText.value = "未收到确认，请检查下载器是否开启并重新打开地图";
      } finally {
        clearTimeout(timer);
        sending.value = false;
      }
      return;
    }
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(task, null, 2)], { type: "application/json" }),
    );
    const link = document.createElement("a");
    link.href = url;
    const tag = task.name ? `${task.name}-` : "";
    link.download = `sat-${tag}${task.provider}-z${task.zoom}.satjob.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    statusText.value = "任务已导出，请用 Windows 本地下载器 (.exe) 打开";
  }

  const startDownload = async () => {
    commitTiandituKey();
    let bounds: L.LatLngBounds | undefined;
    if (currentMode.value === "rect" && rectLayer.value) {
      bounds = rectLayer.value.getBounds();
    } else if (currentMode.value === "polygon" && cityLayer.value) {
      bounds = (cityLayer.value as L.GeoJSON).getBounds();
    }

    if (!bounds) return;
    if (oversized.value) {
      statusText.value = "瓦片数量过多，请使用本地下载器或降低级别";
      return;
    }

    const format = fileFormat.value;
    const center = bounds.getCenter();
    const rectify =
      correctGcj.value &&
      center.lng >= 72 &&
      center.lng <= 138 &&
      center.lat >= 0.8 &&
      center.lat <= 56;
    const name =
      currentMode.value === "polygon"
        ? selectedData.value?.name || searchQuery.value
        : "terra_snap_map";
    isDownloading.value = true;
    downloadProgress.value = 0;
    statusText.value = "准备下载…";

    const z = zoomLevel.value;
    const nw = bounds.getNorthWest();
    const se = bounds.getSouthEast();

    const tMin = latLonToTile(nw.lat, nw.lng, z);
    const tMax = latLonToTile(se.lat, se.lng, z);

    const minX = Math.min(tMin.x, tMax.x);
    const maxX = Math.max(tMin.x, tMax.x);
    const minY = Math.min(tMin.y, tMax.y);
    const maxY = Math.max(tMin.y, tMax.y);

    const tilesX = maxX - minX + 1;
    const tilesY = maxY - minY + 1;
    const totalTiles = tilesX * tilesY;

    const canvas = document.createElement("canvas");
    canvas.width = tilesX * 256;
    canvas.height = tilesY * 256;
    const ctx = canvas.getContext("2d");

    if (!ctx) {
      isDownloading.value = false;
      return;
    }

    let loaded = 0;
    const clipGeometry =
      currentMode.value === "polygon" ? cityGeoJSON.value : null;
    const activeBaseMap =
      baseMapOptions.find((item) => item.id === currentBaseMap.value) ||
      baseMapOptions[0];
    if (!activeBaseMap) {
      isDownloading.value = false;
      return;
    }
    const overlay = activeLabels.value;
    const output = overlay ? mode.value : "base";
    const sources =
      output === "both"
        ? [activeBaseMap.url, overlay]
        : [output === "labels" ? overlay : activeBaseMap.url];
    let queue = Array.from({ length: totalTiles }, (_, index) => index);
    let denied = "";
    while (queue.length) {
      const gaps: number[] = [];
      async function worker() {
        while (queue.length && !denied) {
          const index = queue.pop()!;
          const col = index % tilesX;
          const row = Math.floor(index / tilesX);
          ctx!.clearRect(col * 256, row * 256, 256, 256);
          try {
            for (const url of sources) {
              const tile = await loadTile(url, minX + col, minY + row, z);
              try {
                ctx!.drawImage(tile, col * 256, row * 256);
              } finally {
                tile.close();
              }
            }
            downloadProgress.value = Math.floor((++loaded / totalTiles) * 100);
          } catch (error) {
            gaps.push(index);
            if (
              error instanceof Error &&
              ["401", "403", "429"].includes(error.message)
            ) {
              denied = error.message;
            }
            if (gaps.length >= 8 && !loaded) denied = "网络或图源不可用";
          }
        }
      }
      await Promise.all(
        Array.from({ length: Math.min(8, queue.length) }, worker),
      );
      if (
        denied ||
        (gaps.length &&
          !confirm("尚缺 " + gaps.length + " 个瓦片位置，是否仅补下载缺失部分？"))
      ) {
        isDownloading.value = false;
        statusText.value = denied
          ? "下载中止，请检查网络、密钥和配额 " + denied
          : "已取消补下载";
        return;
      }
      queue = gaps;
    }

    if (clipGeometry) {
      statusText.value = "应用行政区轮廓裁剪…";
      ctx.globalCompositeOperation = "destination-in";
      ctx.beginPath();

      const originWorldPixelX = minX * 256;
      const originWorldPixelY = minY * 256;

      const getCanvasPixel = (lat: number, lng: number): Point => {
        const p = project(lat, lng, z);
        return {
          x: p.x - originWorldPixelX,
          y: p.y - originWorldPixelY,
        };
      };

      drawGeoJSONPath(ctx, clipGeometry, getCanvasPixel);
      ctx.fill();
      ctx.globalCompositeOperation = "source-over";
    }

    statusText.value = "正在编码导出影像…";

    const pNW = project(nw.lat, nw.lng, z);
    const pSE = project(se.lat, se.lng, z);
    const originX = minX * 256;
    const originY = minY * 256;

    let cropX = pNW.x - originX;
    let cropY = pNW.y - originY;
    let cropW = pSE.x - pNW.x;
    let cropH = pSE.y - pNW.y;

    cropX = Math.max(0, cropX);
    cropY = Math.max(0, cropY);
    if (cropX + cropW > canvas.width) cropW = canvas.width - cropX;
    if (cropY + cropH > canvas.height) cropH = canvas.height - cropY;

    const finalCanvas = document.createElement("canvas");
    finalCanvas.width = cropW;
    finalCanvas.height = cropH;
    const finalCtx = finalCanvas.getContext("2d");

    if (finalCtx) {
      finalCtx.drawImage(
        canvas,
        cropX,
        cropY,
        cropW,
        cropH,
        0,
        0,
        cropW,
        cropH,
      );

      canvas.width = canvas.height = 0;
      try {
        const blob =
          format === "tif"
            ? geoTiff(finalCtx, originX + cropX, originY + cropY, z, rectify)
            : await new Promise<Blob | null>((resolve) =>
                finalCanvas.toBlob(resolve, "image/png"),
              );
        if (!blob) throw new Error("图片编码失败");
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${name}_${activeBaseMap.id}_z${z}_${output}.${format}`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
        statusText.value = "导出下载完成";
      } catch {
        statusText.value = "导出失败，请缩小范围后重试";
      } finally {
        isDownloading.value = false;
      }
    } else {
      isDownloading.value = false;
      statusText.value = "无法创建输出画布";
    }
  };

  const latLonToTile = (lat: number, lon: number, zoom: number): TileCoord => {
    const x = Math.floor(((lon + 180) / 360) * Math.pow(2, zoom));
    const y = Math.floor(
      ((1 -
        Math.log(
          Math.tan((lat * Math.PI) / 180) + 1 / Math.cos((lat * Math.PI) / 180),
        ) /
          Math.PI) /
        2) *
        Math.pow(2, zoom),
    );
    return { x, y };
  };

  const project = (lat: number, lng: number, zoom: number): Point => {
    let siny = Math.sin((lat * Math.PI) / 180);
    siny = Math.min(Math.max(siny, -0.9999), 0.9999);
    return {
      x: (256 * Math.pow(2, zoom) * (lng + 180)) / 360,
      y:
        256 *
        Math.pow(2, zoom) *
        (0.5 - Math.log((1 + siny) / (1 - siny)) / (4 * Math.PI)),
    };
  };

  const drawGeoJSONPath = (
    ctx: CanvasRenderingContext2D,
    geometry: GeoJSONResult,
    converter: (lat: number, lng: number) => Point,
  ) => {
    if (geometry.type === "Polygon") {
      drawPolygonCoordinates(ctx, geometry.coordinates, converter);
    } else if (geometry.type === "MultiPolygon") {
      geometry.coordinates.forEach((polyCoords: any[]) => {
        drawPolygonCoordinates(ctx, polyCoords, converter);
      });
    }
  };

  const drawPolygonCoordinates = (
    ctx: CanvasRenderingContext2D,
    coordinates: any[],
    converter: (lat: number, lng: number) => Point,
  ) => {
    coordinates.forEach((ring: any[]) => {
      ring.forEach((coord, index) => {
        const p = converter(coord[1], coord[0]);
        if (index === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      });
      ctx.closePath();
    });
  };
</script>

<style scoped>
  :deep(.leaflet-bottom) {
    display: none;
  }
</style>
