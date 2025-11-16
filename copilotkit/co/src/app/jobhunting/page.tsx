"use client";

import { useCoAgent, useCopilotAction } from "@copilotkit/react-core";
import { CopilotKitCSSProperties, CopilotSidebar } from "@copilotkit/react-ui";
import { useState } from "react";

export default function JobHuntingPage() {
  const [selectedAgent, setSelectedAgent] = useState<"job_agent" | "cv_agent" | "word_agent">("job_agent");
  const [themeColor, setThemeColor] = useState("#6366f1");

  // Frontend Action: 切换 Agent
  useCopilotAction({
    name: "switchAgent",
    parameters: [{
      name: "agentType",
      description: "The agent to switch to: job_agent (for job search), cv_agent (for CV analysis), or word_agent (for Word document operations)",
      required: true, 
    }],
    handler({ agentType }) {
      setSelectedAgent(agentType as any);
    },
  });

  return (
    <main style={{ "--copilot-kit-primary-color": themeColor } as CopilotKitCSSProperties}>
      <JobHuntingContent 
        selectedAgent={selectedAgent} 
        setSelectedAgent={setSelectedAgent}
        themeColor={themeColor}
      />
      <CopilotSidebar
        clickOutsideToClose={false}
        defaultOpen={true}
        labels={{
          title: "求职助手 AI",
          initial: `👋 你好！我是你的求职助手。我可以帮你：

**职位搜索** (job_agent):
- 搜索特定城市的职位
- 分析职位要求
- 过滤和推荐职位

**简历分析** (cv_agent):
- 创建和编辑简历
- 分析简历内容
- 优化简历格式

**文档操作** (word_agent):
- 创建 Word 文档
- 编辑简历和求职信
- 格式化文档

当前使用的是: **${selectedAgent}**

试试这些命令:
- "搜索北京的 Python 工程师职位"
- "创建一份软件工程师简历"
- "在文档中添加个人介绍"`
        }}
      />
    </main>
  );
}

// State for different agents
type JobSearchState = {
  jobs: Array<{
    title: string;
    company: string;
    location: string;
    salary?: string;
  }>;
  searchQuery?: string;
}

type CVState = {
  resumes: Array<{
    title: string;
    lastModified: string;
  }>;
  currentResume?: string;
}

type WordDocState = {
  documents: Array<{
    name: string;
    path: string;
  }>;
  currentDocument?: string;
}

function JobHuntingContent({ 
  selectedAgent, 
  setSelectedAgent,
  themeColor 
}: { 
  selectedAgent: "job_agent" | "cv_agent" | "word_agent";
  setSelectedAgent: (agent: "job_agent" | "cv_agent" | "word_agent") => void;
  themeColor: string;
}) {
  
  // Job Search Agent State
  const { state: jobState, setState: setJobState } = useCoAgent<JobSearchState>({
    name: "job_agent",
    initialState: {
      jobs: [],
    },
  });

  // CV Agent State
  const { state: cvState, setState: setCVState } = useCoAgent<CVState>({
    name: "cv_agent",
    initialState: {
      resumes: [],
    },
  });

  // Word Agent State
  const { state: wordState, setState: setWordState } = useCoAgent<WordDocState>({
    name: "word_agent",
    initialState: {
      documents: [],
    },
  });

  // Frontend Actions for Job Agent
  useCopilotAction({
    name: "addJob",
    parameters: [
      { name: "title", type: "string", required: true },
      { name: "company", type: "string", required: true },
      { name: "location", type: "string", required: true },
      { name: "salary", type: "string", required: false },
    ],
    handler: ({ title, company, location, salary }) => {
      setJobState({
        ...jobState,
        jobs: [...(jobState.jobs || []), { title, company, location, salary }],
      });
    },
  });

  // Frontend Actions for CV Agent
  useCopilotAction({
    name: "addResume",
    parameters: [
      { name: "title", type: "string", required: true },
      { name: "lastModified", type: "string", required: true },
    ],
    handler: ({ title, lastModified }) => {
      setCVState({
        ...cvState,
        resumes: [...(cvState.resumes || []), { title, lastModified }],
      });
    },
  });

  // Frontend Actions for Word Agent
  useCopilotAction({
    name: "addDocument",
    parameters: [
      { name: "name", type: "string", required: true },
      { name: "path", type: "string", required: true },
    ],
    handler: ({ name, path }) => {
      setWordState({
        ...wordState,
        documents: [...(wordState.documents || []), { name, path }],
      });
    },
  });

  // Generative UI: 显示职位详情
  useCopilotAction({
    name: "show_job_details",
    description: "Display job details in a card",
    available: "disabled",
    parameters: [
      { name: "title", type: "string", required: true },
      { name: "company", type: "string", required: true },
      { name: "description", type: "string", required: true },
    ],
    render: ({ args }) => {
      return <JobCard 
        title={args.title || ""} 
        company={args.company || ""} 
        description={args.description || ""} 
        themeColor={themeColor} 
      />
    },
  });

  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="h-screen w-screen flex justify-center items-center flex-col transition-colors duration-300"
    >
      <div className="bg-white/20 backdrop-blur-md p-8 rounded-2xl shadow-xl max-w-4xl w-full max-h-[80vh] overflow-y-auto">
        <h1 className="text-4xl font-bold text-white mb-2 text-center">求职助手</h1>
        <p className="text-gray-200 text-center italic mb-6">选择一个助手开始你的求职之旅</p>
        
        {/* Agent 选择器 */}
        <div className="flex gap-4 mb-6 justify-center">
          <AgentButton
            active={selectedAgent === "job_agent"}
            onClick={() => setSelectedAgent("job_agent")}
            icon="🔍"
            label="职位搜索"
          />
          <AgentButton
            active={selectedAgent === "cv_agent"}
            onClick={() => setSelectedAgent("cv_agent")}
            icon="📄"
            label="简历分析"
          />
          <AgentButton
            active={selectedAgent === "word_agent"}
            onClick={() => setSelectedAgent("word_agent")}
            icon="📝"
            label="文档操作"
          />
        </div>

        <hr className="border-white/20 my-6" />

        {/* 根据选择的 Agent 显示不同的内容 */}
        {selectedAgent === "job_agent" && (
          <div>
            <h2 className="text-2xl font-bold text-white mb-4">找到的职位</h2>
            {jobState.jobs && jobState.jobs.length > 0 ? (
              <div className="grid gap-3">
                {jobState.jobs.map((job, index) => (
                  <div key={index} className="bg-white/15 p-4 rounded-xl text-white hover:bg-white/20 transition-all">
                    <h3 className="font-bold text-lg">{job.title}</h3>
                    <p className="text-gray-200">{job.company} · {job.location}</p>
                    {job.salary && <p className="text-green-300 mt-1">{job.salary}</p>}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-center text-white/80 italic">暂无职位。试试让 AI 帮你搜索！</p>
            )}
          </div>
        )}

        {selectedAgent === "cv_agent" && (
          <div>
            <h2 className="text-2xl font-bold text-white mb-4">你的简历</h2>
            {cvState.resumes && cvState.resumes.length > 0 ? (
              <div className="grid gap-3">
                {cvState.resumes.map((resume, index) => (
                  <div key={index} className="bg-white/15 p-4 rounded-xl text-white hover:bg-white/20 transition-all">
                    <h3 className="font-bold text-lg">{resume.title}</h3>
                    <p className="text-gray-200 text-sm">最后修改: {resume.lastModified}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-center text-white/80 italic">暂无简历。让 AI 帮你创建一份！</p>
            )}
          </div>
        )}

        {selectedAgent === "word_agent" && (
          <div>
            <h2 className="text-2xl font-bold text-white mb-4">文档列表</h2>
            {wordState.documents && wordState.documents.length > 0 ? (
              <div className="grid gap-3">
                {wordState.documents.map((doc, index) => (
                  <div key={index} className="bg-white/15 p-4 rounded-xl text-white hover:bg-white/20 transition-all">
                    <h3 className="font-bold text-lg">{doc.name}</h3>
                    <p className="text-gray-200 text-sm font-mono text-xs">{doc.path}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-center text-white/80 italic">暂无文档。让 AI 帮你创建！</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// Agent 按钮组件
function AgentButton({ 
  active, 
  onClick, 
  icon, 
  label 
}: { 
  active: boolean; 
  onClick: () => void; 
  icon: string; 
  label: string; 
}) {
  return (
    <button
      onClick={onClick}
      className={`px-6 py-3 rounded-xl font-semibold transition-all ${
        active 
          ? "bg-white text-indigo-600 shadow-lg scale-105" 
          : "bg-white/20 text-white hover:bg-white/30"
      }`}
    >
      <span className="mr-2">{icon}</span>
      {label}
    </button>
  );
}

// 职位卡片组件
function JobCard({ 
  title, 
  company, 
  description, 
  themeColor 
}: { 
  title: string; 
  company: string; 
  description: string; 
  themeColor: string;
}) {
  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="rounded-xl shadow-xl mt-6 mb-4 max-w-md w-full"
    >
      <div className="bg-white/20 p-6 w-full">
        <h3 className="text-2xl font-bold text-white mb-2">{title}</h3>
        <p className="text-white/90 text-lg mb-4">{company}</p>
        <div className="text-white/80 text-sm leading-relaxed">
          {description}
        </div>
      </div>
    </div>
  );
}
