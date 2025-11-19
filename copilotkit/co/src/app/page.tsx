"use client";

import { useCoAgent, useCopilotAction } from "@copilotkit/react-core";
import { CopilotKitCSSProperties, CopilotSidebar } from "@copilotkit/react-ui";
import { useState } from "react";
import { useRouter } from "next/navigation";

export default function CopilotKitPage() {
  const [themeColor, setThemeColor] = useState("#6366f1");
  const router = useRouter();

  // 🪁 Frontend Actions: https://docs.copilotkit.ai/guides/frontend-actions
  useCopilotAction({
    name: "setThemeColor",
    parameters: [{
      name: "themeColor",
      description: "The theme color to set. Make sure to pick nice colors.",
      required: true, 
    }],
    handler({ themeColor }) {
      setThemeColor(themeColor);
    },
  });

  return (
    <main style={{ "--copilot-kit-primary-color": themeColor } as CopilotKitCSSProperties}>
      <YourMainContent themeColor={themeColor} router={router} />
      <CopilotSidebar
        clickOutsideToClose={false}
        defaultOpen={true}
        labels={{
          title: "求职助手 AI",
          initial: "👋 欢迎使用求职助手！\n\n这里有三个智能助手可以帮助你：\n\n📍 **job_agent** - 职位搜索\n   搜索和分析职位信息\n\n📄 **cv_agent** - 简历分析\n   创建和优化简历\n\n📝 **word_agent** - 文档操作\n   管理 Word 文档\n\n💡 **快速开始**：\n- 点击下方按钮访问专业求职助手界面\n- 或直接说：\"帮我搜索北京的Python工程师职位\""
        }}
      />
    </main>
  );
}

// State of the agent, make sure this aligns with your agent's state.
type AgentState = {
  suggestions: string[];
}

function YourMainContent({ themeColor, router }: { themeColor: string; router: any }) {
  // 🪁 Shared State: https://docs.copilotkit.ai/coagents/shared-state
  const { state, setState } = useCoAgent<AgentState>({
    name: "word_agent",  // 改为使用 job_agent
    initialState: {
      suggestions: [
        "试试访问求职助手页面开始你的求职之旅",
      ],
    },
  })

  // 🪁 Frontend Actions: https://docs.copilotkit.ai/coagents/frontend-actions
  useCopilotAction({
    name: "addSuggestion",
    parameters: [{
      name: "suggestion",
      description: "A job hunting suggestion or tip.",
      required: true,
    }],
    handler: ({ suggestion }) => {
      setState({
        ...state,
        suggestions: [...(state.suggestions || []), suggestion],
      });
    },
  });

  //🪁 Generative UI: https://docs.copilotkit.ai/coagents/generative-ui
  useCopilotAction({
    name: "show_job_preview",
    description: "Show a job preview card.",
    available: "disabled",
    parameters: [
      { name: "title", type: "string", required: true },
      { name: "company", type: "string", required: true },
    ],
    render: ({ args }) => {
      return <JobPreviewCard title={args.title || ""} company={args.company || ""} themeColor={themeColor} />
    },
  });

  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="h-screen w-screen flex justify-center items-center flex-col transition-colors duration-300"
    >
      <div className="bg-white/20 backdrop-blur-md p-8 rounded-2xl shadow-xl max-w-2xl w-full">
        <h1 className="text-4xl font-bold text-white mb-2 text-center">求职助手 AI</h1>
        <p className="text-gray-200 text-center italic mb-6">智能求职，从这里开始 🚀</p>
        
        {/* 导航按钮 */}
        <div className="flex justify-center mb-6">
          <button
            onClick={() => router.push('/jobhunting')}
            className="bg-white text-indigo-600 px-8 py-4 rounded-xl font-bold text-lg shadow-lg hover:shadow-xl hover:scale-105 transition-all"
          >
            🎯 进入求职助手
          </button>
        </div>
        
        <hr className="border-white/20 my-6" />
        <div className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold text-white mb-2">建议和提示</h2>
          {state.suggestions?.map((suggestion, index) => (
            <div 
              key={index} 
              className="bg-white/15 p-4 rounded-xl text-white relative group hover:bg-white/20 transition-all"
            >
              <p className="pr-8">{suggestion}</p>
              <button 
                onClick={() => setState({
                  ...state,
                  suggestions: (state.suggestions || []).filter((_, i) => i !== index),
                })}
                className="absolute right-3 top-3 opacity-0 group-hover:opacity-100 transition-opacity 
                  bg-red-500 hover:bg-red-600 text-white rounded-full h-6 w-6 flex items-center justify-center"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
        {state.suggestions?.length === 0 && <p className="text-center text-white/80 italic my-8">
          暂无建议。试试和 AI 对话！
        </p>}
      </div>
    </div>
  );
}

// Job preview card component
function JobPreviewCard({ title, company, themeColor }: { title: string; company: string; themeColor: string }) {
  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="rounded-xl shadow-xl mt-6 mb-4 max-w-md w-full"
    >
      <div className="bg-white/20 p-6 w-full">
        <h3 className="text-2xl font-bold text-white mb-2">{title}</h3>
        <p className="text-white/90 text-lg">{company}</p>
        <div className="mt-4 pt-4 border-t border-white/30">
          <p className="text-white/80 text-sm">点击查看详情 →</p>
        </div>
      </div>
    </div>
  );
}
