<template>
  <div class="relative w-full" ref="containerRef">
    <div
      class="relative flex items-center w-full h-9 bg-slate-50 dark:bg-slate-800/80 border rounded-lg transition-all duration-150"
      :class="[
        isOpen
          ? 'border-blue-500 bg-white dark:bg-slate-800 ring-2 ring-blue-500/15 dark:ring-blue-400/20'
          : 'border-slate-200 hover:border-slate-300 dark:border-slate-700 dark:hover:border-slate-600',
        disabled ? 'opacity-60 cursor-not-allowed' : 'cursor-text',
      ]"
      @click="triggerFocus">
      <!-- Search Icon -->
      <span class="pl-2.5 pr-1.5 text-slate-400 dark:text-slate-500 pointer-events-none shrink-0">
        <svg
          v-if="!loading"
          xmlns="http://www.w3.org/2000/svg"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round">
          <circle cx="11" cy="11" r="8"></circle>
          <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
        </svg>
        <svg
          v-else
          class="animate-spin"
          xmlns="http://www.w3.org/2000/svg"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2">
          <path d="M21 12a9 9 0 1 1-6.219-8.56"></path>
        </svg>
      </span>

      <input
        ref="inputRef"
        type="text"
        :value="displayValue"
        :placeholder="inputPlaceholder"
        :disabled="disabled"
        class="w-full pr-14 py-1.5 bg-transparent outline-none text-xs font-medium text-slate-700 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-500"
        @input="handleInput"
        @focus="handleFocus"
        @blur="handleBlur"
        @keydown.esc="handleEscape" />

      <!-- Clear Button -->
      <button
        v-if="modelValue && !disabled"
        type="button"
        title="清除行政区选区"
        class="absolute right-7 p-1 text-slate-400 hover:text-slate-600 dark:text-slate-500 dark:hover:text-slate-300 rounded cursor-pointer transition-colors"
        @mousedown.prevent="handleClear">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="13"
          height="13"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
          stroke-linecap="round"
          stroke-linejoin="round">
          <line x1="18" y1="6" x2="6" y2="18"></line>
          <line x1="6" y1="6" x2="18" y2="18"></line>
        </svg>
      </button>

      <!-- Chevron -->
      <span
        class="absolute right-2.5 text-slate-400 dark:text-slate-500 pointer-events-none transition-transform duration-150"
        :class="{ 'rotate-180': isOpen }">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round">
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
      </span>
    </div>

    <!-- Dropdown Panel -->
    <div
      v-show="isOpen"
      class="absolute z-50 w-full mt-1.5 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl shadow-xl overflow-hidden">
      <div
        v-if="loading"
        class="py-5 text-center text-slate-400 dark:text-slate-500 text-xs">
        正在加载行政区划目录…
      </div>
      <div
        v-else-if="error"
        class="py-4 px-3 text-center text-xs text-rose-500 dark:text-rose-400 flex flex-col items-center gap-1.5">
        <span>{{ error }}</span>
        <button
          type="button"
          class="px-2.5 py-1 rounded-md bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-600 cursor-pointer"
          @mousedown.prevent="emits('retry')">
          重新加载
        </button>
      </div>
      <div
        v-else-if="filteredOptions.length === 0"
        class="py-5 text-center text-slate-400 dark:text-slate-500 text-xs">
        未找到匹配的省/市/区县（支持名称或 6 位区划代码）
      </div>

      <div
        v-else
        ref="dropdownRef"
        class="overflow-y-auto custom-scrollbar"
        :style="{ height: `${Math.min(dropdownHeight, totalHeight)}px` }"
        @scroll="handleScroll"
        @mousedown.prevent>
        <div :style="{ height: `${totalHeight}px`, position: 'relative' }">
          <div :style="{ transform: `translateY(${offsetY}px)` }">
            <div
              v-for="item in visibleOptions"
              :key="item.adcode"
              class="px-3 flex items-center gap-2 text-xs cursor-pointer transition-colors duration-100"
              :style="{ height: `${itemHeight}px` }"
              :class="[
                modelValue === item.adcode
                  ? 'bg-blue-50 dark:bg-blue-500/15 font-semibold text-blue-600 dark:text-blue-400'
                  : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-700/60',
              ]"
              @click="handleSelect(item)">
              <span class="truncate">{{ item.name }}</span>
              <span
                v-if="item.level"
                class="shrink-0 px-1.5 py-0.5 rounded text-[10px] font-medium"
                :class="levelBadgeClass(item.level)">
                {{ formatLevel(item.level) }}
              </span>
              <span class="ml-auto text-[10px] text-slate-400 dark:text-slate-500 tabular-nums">
                {{ item.adcode }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
  import { ref, computed, nextTick } from "vue";

  interface Option {
    name: string;
    adcode: string | number;
    level?: string;
    pinyin?: string[];
  }

  interface Props {
    modelValue?: string | number | null;
    options?: Option[];
    placeholder?: string;
    itemHeight?: number;
    dropdownHeight?: number;
    disabled?: boolean;
    loading?: boolean;
    error?: string;
  }

  const props = withDefaults(defineProps<Props>(), {
    options: () => [],
    placeholder: "搜索省、市、区县名称或代码…",
    itemHeight: 32,
    dropdownHeight: 240,
    disabled: false,
    loading: false,
    error: "",
  });

  const emits = defineEmits<{
    (e: "update:modelValue", value: number | string | undefined): void;
    (e: "clear"): void;
    (e: "retry"): void;
  }>();

  const isOpen = ref(false);
  const inputRef = ref<HTMLInputElement | null>(null);
  const dropdownRef = ref<HTMLDivElement | null>(null);

  const searchQuery = ref("");
  const scrollTop = ref(0);

  const selectedLabel = computed(() => {
    const target = props.options.find((op) => op.adcode === props.modelValue);
    return target ? target.name : "";
  });

  const inputPlaceholder = computed(() => {
    if (isOpen.value && selectedLabel.value) {
      return `当前：${selectedLabel.value}（输入关键字筛选）`;
    }
    return selectedLabel.value ? "" : props.placeholder;
  });

  const displayValue = computed(() => {
    if (isOpen.value) {
      return searchQuery.value;
    }
    return selectedLabel.value;
  });

  const filteredOptions = computed(() => {
    const raw = searchQuery.value.trim().toLowerCase();
    if (!raw) return props.options;
    return props.options.filter((op) => {
      if (String(op.name).toLowerCase().includes(raw)) return true;
      if (String(op.adcode).includes(raw)) return true;
      if (Array.isArray(op.pinyin)) {
        const full = op.pinyin.join("").toLowerCase();
        const initials = op.pinyin.map((p) => p[0] || "").join("").toLowerCase();
        if (full.includes(raw) || initials.includes(raw)) return true;
      }
      return false;
    });
  });

  const totalHeight = computed(
    () => filteredOptions.value.length * props.itemHeight,
  );

  const visibleCount = computed(
    () => Math.ceil(props.dropdownHeight / props.itemHeight) + 4,
  );

  const startIndex = computed(() =>
    Math.floor(scrollTop.value / props.itemHeight),
  );

  const endIndex = computed(() =>
    Math.min(
      startIndex.value + visibleCount.value,
      filteredOptions.value.length,
    ),
  );

  const visibleOptions = computed(() =>
    filteredOptions.value.slice(startIndex.value, endIndex.value),
  );

  const offsetY = computed(() => startIndex.value * props.itemHeight);

  function formatLevel(level?: string) {
    switch (level) {
      case "country":
        return "全国";
      case "province":
        return "省级";
      case "city":
        return "地市";
      case "district":
        return "区县";
      default:
        return level || "";
    }
  }

  function levelBadgeClass(level?: string) {
    switch (level) {
      case "province":
        return "bg-purple-50 text-purple-600 dark:bg-purple-500/15 dark:text-purple-300";
      case "city":
        return "bg-sky-50 text-sky-600 dark:bg-sky-500/15 dark:text-sky-300";
      case "district":
        return "bg-emerald-50 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-300";
      default:
        return "bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300";
    }
  }

  const handleScroll = (e: Event) => {
    const target = e.target as HTMLElement;
    scrollTop.value = target.scrollTop;
  };

  const triggerFocus = () => {
    if (props.disabled) return;
    inputRef.value?.focus();
  };

  const handleFocus = () => {
    isOpen.value = true;
    searchQuery.value = "";
    nextTick(() => {
      scrollTop.value = 0;
      if (dropdownRef.value) dropdownRef.value.scrollTop = 0;
    });
  };

  const handleInput = (e: Event) => {
    searchQuery.value = (e.target as HTMLInputElement).value;
    scrollTop.value = 0;
    if (dropdownRef.value) dropdownRef.value.scrollTop = 0;
  };

  const handleSelect = (item: Option) => {
    emits("update:modelValue", item.adcode);
    isOpen.value = false;
    searchQuery.value = "";
    inputRef.value?.blur();
  };

  const handleClear = () => {
    emits("update:modelValue", undefined);
    emits("clear");
    isOpen.value = false;
    searchQuery.value = "";
  };

  const handleEscape = () => {
    isOpen.value = false;
    searchQuery.value = "";
    inputRef.value?.blur();
  };

  const handleBlur = () => {
    isOpen.value = false;
    searchQuery.value = "";
  };
</script>
