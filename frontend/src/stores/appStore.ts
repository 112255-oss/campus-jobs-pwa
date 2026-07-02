import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface JobFilter {
  keywords: string[];
  excludeKeywords: string[];
  locations: string[];
  pushEnabled: boolean;
}

interface AppState {
  // 暗色模式
  darkMode: boolean;
  toggleDarkMode: () => void;

  // 来源筛选
  sourceFilter: 'all' | 'sxu_jysd' | 'tyut';
  setSourceFilter: (filter: 'all' | 'sxu_jysd' | 'tyut') => void;

  // 搜索关键词
  searchQuery: string;
  setSearchQuery: (query: string) => void;

  // 用户过滤器
  filter: JobFilter;
  setFilter: (filter: Partial<JobFilter>) => void;
  addKeyword: (keyword: string) => void;
  removeKeyword: (keyword: string) => void;
  addExcludeKeyword: (keyword: string) => void;
  removeExcludeKeyword: (keyword: string) => void;
  addLocation: (location: string) => void;
  removeLocation: (location: string) => void;
  togglePush: () => void;

  // WxPusher UID
  wxpusherUid: string;
  setWxpusherUid: (uid: string) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      darkMode: false,
      toggleDarkMode: () =>
        set((state) => {
          const newMode = !state.darkMode;
          document.documentElement.classList.toggle('dark', newMode);
          return { darkMode: newMode };
        }),

      sourceFilter: 'all',
      setSourceFilter: (filter) => set({ sourceFilter: filter }),

      searchQuery: '',
      setSearchQuery: (query) => set({ searchQuery: query }),

      filter: {
        keywords: [],
        excludeKeywords: [],
        locations: [],
        pushEnabled: true,
      },
      setFilter: (partial) =>
        set((state) => ({ filter: { ...state.filter, ...partial } })),

      addKeyword: (keyword) =>
        set((state) => ({
          filter: {
            ...state.filter,
            keywords: state.filter.keywords.includes(keyword)
              ? state.filter.keywords
              : [...state.filter.keywords, keyword],
          },
        })),
      removeKeyword: (keyword) =>
        set((state) => ({
          filter: {
            ...state.filter,
            keywords: state.filter.keywords.filter((k) => k !== keyword),
          },
        })),
      addExcludeKeyword: (keyword) =>
        set((state) => ({
          filter: {
            ...state.filter,
            excludeKeywords: state.filter.excludeKeywords.includes(keyword)
              ? state.filter.excludeKeywords
              : [...state.filter.excludeKeywords, keyword],
          },
        })),
      removeExcludeKeyword: (keyword) =>
        set((state) => ({
          filter: {
            ...state.filter,
            excludeKeywords: state.filter.excludeKeywords.filter((k) => k !== keyword),
          },
        })),
      addLocation: (location) =>
        set((state) => ({
          filter: {
            ...state.filter,
            locations: state.filter.locations.includes(location)
              ? state.filter.locations
              : [...state.filter.locations, location],
          },
        })),
      removeLocation: (location) =>
        set((state) => ({
          filter: {
            ...state.filter,
            locations: state.filter.locations.filter((l) => l !== location),
          },
        })),
      togglePush: () =>
        set((state) => ({
          filter: { ...state.filter, pushEnabled: !state.filter.pushEnabled },
        })),

      wxpusherUid: '',
      setWxpusherUid: (uid) => set({ wxpusherUid: uid }),
    }),
    {
      name: 'campus-jobs-store',
    }
  )
);
