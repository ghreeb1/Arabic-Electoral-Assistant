import { useState } from 'react';
import {
  Library,
  Bot,
  Landmark,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

import LibraryComponent from './components/Library';
import ChatAssistant from './components/ChatAssistant';

/**
 * Navigation item configuration.
 */
const NAV_ITEMS = [
  {
    id: 'library',
    label: 'المكتبة البحثية',
    sublabel: 'Research Library',
    icon: Library,
  },
  {
    id: 'chat',
    label: 'المساعد المعرفي الذكي',
    sublabel: 'Smart Knowledge Assistant',
    icon: Bot,
  },
];

export default function App() {
  const [activeView, setActiveView] = useState('library');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  return (
    <div className="flex h-screen overflow-hidden bg-surface" dir="rtl">
      {/* ───────── Sidebar ───────── */}
      <aside
        className={`
          flex flex-col h-screen bg-[#1a429b] text-white
          transition-all duration-200 ease-in-out flex-shrink-0
          ${sidebarCollapsed ? 'w-[68px]' : 'w-[280px]'}
        `}
      >
        {/* Header / Brand */}
        <div className="px-4 pt-6 pb-5 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-white/10 flex items-center justify-center flex-shrink-0">
              <Landmark className="w-5 h-5 text-white" />
            </div>
            {!sidebarCollapsed && (
              <div className="min-w-0 text-start">
                <h1 className="text-[14px] font-bold leading-tight truncate text-white">
                  نظام المعرفة الانتخابية
                </h1>
                <p className="text-[11px] text-white/60 leading-tight mt-1 truncate">
                  منصة مؤسسية للبحث والمعرفة
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-6 px-2 space-y-1">
          {!sidebarCollapsed && (
            <p className="px-3 text-[11px] font-bold uppercase tracking-wider text-white/40 mb-3 text-start">
              الأقسام
            </p>
          )}
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;

            return (
              <button
                key={item.id}
                id={`nav-${item.id}`}
                onClick={() => setActiveView(item.id)}
                title={sidebarCollapsed ? item.label : undefined}
                className={`
                  w-full flex items-center gap-3 rounded-lg group
                  transition-all duration-150 cursor-pointer
                  ${sidebarCollapsed ? 'justify-center px-2 py-3' : 'px-3 py-2.5'}
                  ${
                    isActive
                      ? 'bg-white/10 text-white font-medium'
                      : 'text-[#94a3b8] hover:bg-white/5 hover:text-white'
                  }
                `}
              >
                <Icon className={`w-[18px] h-[18px] flex-shrink-0 ${isActive ? 'text-white' : 'text-[#94a3b8] group-hover:text-white'}`} />
                {!sidebarCollapsed && (
                  <div className="text-start min-w-0">
                    <p className={`text-[13px] font-semibold leading-tight truncate ${isActive ? 'text-white' : 'text-[#94a3b8] group-hover:text-white'}`}>
                      {item.label}
                    </p>
                    <p className={`text-[10px] leading-tight mt-0.5 truncate ${isActive ? 'text-white/70' : 'text-[#94a3b8]/70 group-hover:text-white/60'}`}>
                      {item.sublabel}
                    </p>
                  </div>
                )}
              </button>
            );
          })}
        </nav>

        {/* Footer Info */}
        <div className="border-t border-white/10 py-3">
          {!sidebarCollapsed ? (
            <div className="px-4 text-center">
              <p className="text-[11px] text-white/50 font-medium">
                الإصدار 1.0 · بيئة مؤسسية
              </p>
            </div>
          ) : (
            <div className="text-center" title="الإصدار 1.0 · بيئة مؤسسية">
              <span className="text-[10px] text-white/40 font-bold">1.0</span>
            </div>
          )}
        </div>

        {/* Collapse Toggle */}
        <div className="px-2 pb-4">
          <button
            id="sidebar-toggle"
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="
              w-full flex items-center justify-center
              py-2 rounded-lg text-white/60
              hover:bg-white/5 hover:text-white
              transition-default cursor-pointer
            "
            title={sidebarCollapsed ? 'توسيع القائمة' : 'طي القائمة'}
          >
            {sidebarCollapsed ? (
              <ChevronLeft className="w-4 h-4" />
            ) : (
              <ChevronRight className="w-4 h-4" />
            )}
          </button>
        </div>
      </aside>

      {/* ───────── Main Content ───────── */}
      <main className="flex-1 flex flex-col h-screen overflow-hidden">
        {/* Page Content */}
        {/*
          Both components are always mounted so their internal state
          (search results, chat history) survives tab switches.
          Visibility is controlled purely via CSS display, not by unmounting.
        */}
        <div className="flex-1 overflow-hidden">
          <div className={activeView === 'library' ? 'h-full' : 'hidden'}>
            <LibraryComponent />
          </div>
          <div className={activeView === 'chat' ? 'h-full' : 'hidden'}>
            <ChatAssistant />
          </div>
        </div>
      </main>
    </div>
  );
}
