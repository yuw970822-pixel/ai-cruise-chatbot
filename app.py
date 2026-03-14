import json
import os
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
FAQ_FILE = os.path.join(DATA_DIR, 'faqs.json')
ROUTES_FILE = os.path.join(DATA_DIR, 'routes.json')
POLICIES_FILE = os.path.join(DATA_DIR, 'policies.json')
EMERGENCIES_FILE = os.path.join(DATA_DIR, 'emergencies.json')


def load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


faqs = load_json(FAQ_FILE)
routes = load_json(ROUTES_FILE)
policies = load_json(POLICIES_FILE)
emergencies = load_json(EMERGENCIES_FILE)

CHAT_LOG_FILE = os.path.join(DATA_DIR, 'chat_logs.json')
chat_logs = load_json(CHAT_LOG_FILE)


def record_chat_log(user_message: str, bot_response: str, response_time_ms: int, transferred: bool, resolved: bool):
    log_item = {
        'id': f'log_{len(chat_logs) + 1:04d}',
        'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'user_message': user_message,
        'bot_response': bot_response,
        'response_time_ms': response_time_ms,
        'transferred': transferred,
        'resolved': resolved
    }
    chat_logs.append(log_item)
    save_json(CHAT_LOG_FILE, chat_logs)


def get_response(user_message: str) -> str:
    """生成智能客服响应"""
    user_message = user_message.lower().strip()

    # 搜索FAQ
    for faq in faqs:
        if any(keyword.lower() in user_message for keyword in faq.get('keywords', [])):
            return faq['answer']

    # 搜索航线信息
    for route in routes:
        if any(keyword.lower() in user_message for keyword in route.get('keywords', [])):
            return f"航线信息：{route['description']}"

    # 搜索政策信息
    for policy in policies:
        if any(keyword.lower() in user_message for keyword in policy.get('keywords', [])):
            return f"政策信息：{policy['content']}"

    # 搜索应急信息
    for emergency in emergencies:
        if any(keyword.lower() in user_message for keyword in emergency.get('keywords', [])):
            return f"⚠️ 重要通知：{emergency['message']}"

    # 默认响应
    return "您好！我是邮轮AI智能客服助手。我可以帮您查询航线信息、预订指导、政策条款等。如需转接人工客服，请告诉我。"


def keyword_search(data_list, query, fields):
    q = query.lower().strip()
    if not q:
        return []

    scores = []
    for item in data_list:
        score = 0
        for field in fields:
            value = item.get(field, "")
            if isinstance(value, list):
                value = " ".join(value)
            if q in str(value).lower():
                score += 1
        if score > 0:
            scores.append((score, item))

    scores.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scores]


@app.route('/')
def index():
    # 计算统计数据
    total_logs = len(chat_logs)
    resolved_count = sum(1 for log in chat_logs if log.get('resolved', False))
    transferred_count = sum(1 for log in chat_logs if log.get('transferred', False))
    avg_response_time = sum(log.get('response_time_ms', 0) for log in chat_logs) / max(total_logs, 1)

    html = """
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>邮轮AI智能客服后台</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script>
            tailwind.config = {
                theme: {
                    extend: {
                        colors: {
                            tech: {
                                50: '#e8f2ff',
                                100: '#cfe3ff',
                                300: '#6ea8ff',
                                500: '#2d6bff',
                                700: '#1b4ee6'
                            }
                        },
                        boxShadow: {
                            glass: '0 20px 50px rgba(0, 0, 0, 0.35)',
                            glow: '0 0 0 1px rgba(255, 255, 255, 0.12), 0 20px 40px rgba(0, 0, 0, 0.4)'
                        }
                    }
                }
            };
        </script>
        <style>
            body {
                background: radial-gradient(circle at top, rgba(45, 107, 255, 0.32), transparent 55%),
                            radial-gradient(circle at 30% 80%, rgba(59, 130, 246, 0.22), transparent 60%),
                            #040611;
                min-height: 100vh;
            }

            .glass {
                background: rgba(255, 255, 255, 0.08);
                backdrop-filter: blur(18px);
                -webkit-backdrop-filter: blur(18px);
                border: 1px solid rgba(255, 255, 255, 0.12);
            }
        </style>
    </head>
    <body class="text-slate-50 antialiased">
        <div class="min-h-screen flex flex-col items-center justify-start px-4 py-14">
            <div class="w-full max-w-6xl space-y-10">
                <header class="glass rounded-3xl p-10 shadow-glass border border-white/10">
                    <div class="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
                        <div class="space-y-3">
                            <h1 class="text-4xl md:text-5xl font-semibold tracking-tight">邮轮AI智能客服后台</h1>
                            <p class="text-slate-200 max-w-2xl leading-relaxed">现代化管理平台，面向知识库、意图识别与对话分析的高效运营中台。</p>
                        </div>
                    </div>
                </header>

                <section class="grid gap-5 md:grid-cols-4">
                    <div class="glass rounded-3xl p-6 shadow-glass border border-white/10 hover:scale-[1.02] transition">
                        <div class="flex items-start justify-between">
                            <div>
                                <p class="text-xs font-medium uppercase tracking-wide text-slate-200">总咨询量</p>
                                <p class="mt-3 text-3xl font-semibold text-white">""" + str(total_logs) + """</p>
                            </div>
                            <div class="rounded-full bg-white/10 p-3">
                                <svg class="w-6 h-6 text-teal-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12h18" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 6h18" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 18h18" />
                                </svg>
                            </div>
                        </div>
                        <p class="mt-4 text-xs text-slate-300">当前所有对话的总条数。</p>
                    </div>

                    <div class="glass rounded-3xl p-6 shadow-glass border border-white/10 hover:scale-[1.02] transition">
                        <div class="flex items-start justify-between">
                            <div>
                                <p class="text-xs font-medium uppercase tracking-wide text-slate-200">自动解决率</p>
                                <p class="mt-3 text-3xl font-semibold text-white">""" + f"{resolved_count/max(total_logs,1)*100:.1f}%" + """</p>
                            </div>
                            <div class="rounded-full bg-white/10 p-3">
                                <svg class="w-6 h-6 text-emerald-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                            </div>
                        </div>
                        <p class="mt-4 text-xs text-slate-300">机器人成功解决用户问题的比例。</p>
                    </div>

                    <div class="glass rounded-3xl p-6 shadow-glass border border-white/10 hover:scale-[1.02] transition">
                        <div class="flex items-start justify-between">
                            <div>
                                <p class="text-xs font-medium uppercase tracking-wide text-slate-200">转人工率</p>
                                <p class="mt-3 text-3xl font-semibold text-white">""" + f"{transferred_count/max(total_logs,1)*100:.1f}%" + """</p>
                            </div>
                            <div class="rounded-full bg-white/10 p-3">
                                <svg class="w-6 h-6 text-amber-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4-4-4" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 8v8" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12h14" />
                                </svg>
                            </div>
                        </div>
                        <p class="mt-4 text-xs text-slate-300">用户发起转人工的频率。</p>
                    </div>

                    <div class="glass rounded-3xl p-6 shadow-glass border border-white/10 hover:scale-[1.02] transition">
                        <div class="flex items-start justify-between">
                            <div>
                                <p class="text-xs font-medium uppercase tracking-wide text-slate-200">平均响应(ms)</p>
                                <p class="mt-3 text-3xl font-semibold text-white">""" + f"{avg_response_time:.0f}ms" + """</p>
                            </div>
                            <div class="rounded-full bg-white/10 p-3">
                                <svg class="w-6 h-6 text-violet-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z" />
                                </svg>
                            </div>
                        </div>
                        <p class="mt-4 text-xs text-slate-300">衡量系统响应速度的关键指标。</p>
                    </div>
                </section>

                <div class="glass rounded-3xl p-8 shadow-glow border border-white/10">
                    <div class="flex flex-col gap-4">
                        <div>
                            <h2 class="text-xl font-semibold">核心模块</h2>
                            <p class="mt-2 text-slate-300">快速进入常用页面，提升日常运维效率。</p>
                        </div>
                        <div class="grid gap-4 lg:grid-cols-3">
                            <a href="/kb" class="group block glass rounded-3xl border border-white/10 p-6 shadow-sm transition hover:border-white/20 hover:shadow-glow">
                                <div class="flex items-start justify-between">
                                    <div>
                                        <h3 class="text-lg font-semibold text-white">知识库</h3>
                                        <p class="mt-1 text-sm text-slate-300">统一管理FAQ、航线、政策与应急内容。</p>
                                    </div>
                                    <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 text-white transition group-hover:bg-white/15">
                                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M21 10c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 18l1.395-3.72A7.982 7.982 0 003 10c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                                        </svg>
                                    </div>
                                </div>
                                <div class="mt-5 text-xs font-medium text-slate-200">立即管理知识库</div>
                            </a>

                            <a href="/logs" class="group block glass rounded-3xl border border-white/10 p-6 shadow-sm transition hover:border-white/20 hover:shadow-glow">
                                <div class="flex items-start justify-between">
                                    <div>
                                        <h3 class="text-lg font-semibold text-white">数据分析</h3>
                                        <p class="mt-1 text-sm text-slate-300">查看对话日志、性能指标与趋势。</p>
                                    </div>
                                    <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 text-white transition group-hover:bg-white/15">
                                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 17v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v8m-6 0a2 2 0 002 2h2a2 2 0 002-2" />
                                        </svg>
                                    </div>
                                </div>
                                <div class="mt-5 text-xs font-medium text-slate-200">立即查看交互日志</div>
                            </a>

                            <a href="/settings" class="group block glass rounded-3xl border border-white/10 p-6 shadow-sm transition hover:border-white/20 hover:shadow-glow">
                                <div class="flex items-start justify-between">
                                    <div>
                                        <h3 class="text-lg font-semibold text-white">系统设置</h3>
                                        <p class="mt-1 text-sm text-slate-300">调整通知、日志策略与知识库刷新。</p>
                                    </div>
                                    <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 text-white transition group-hover:bg-white/15">
                                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37z" />
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                                        </svg>
                                    </div>
                                </div>
                                <div class="mt-5 text-xs font-medium text-slate-200">立即配置系统参数</div>
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    return html



@app.route('/kb')
def kb_page():
    html = """
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>知识库管理</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script>
            tailwind.config = {
                theme: {
                    extend: {
                        colors: {
                            tech: {
                                50: '#e8f2ff',
                                100: '#cfe3ff',
                                300: '#6ea8ff',
                                500: '#2d6bff',
                                700: '#1b4ee6'
                            }
                        },
                        boxShadow: {
                            glass: '0 25px 60px rgba(0, 0, 0, 0.35)',
                            glow: '0 0 0 1px rgba(255, 255, 255, 0.15), 0 18px 40px rgba(0, 0, 0, 0.35)'
                        }
                    }
                }
            };
        </script>
        <style>
            body {
                background: radial-gradient(circle at top, rgba(45, 107, 255, 0.28), transparent 55%),
                            radial-gradient(circle at 15% 85%, rgba(99, 102, 241, 0.18), transparent 60%),
                            #040611;
                min-height: 100vh;
            }

            .glass {
                background: rgba(255, 255, 255, 0.06);
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                border: 1px solid rgba(255, 255, 255, 0.12);
            }

            .tab-active {
                background: rgba(255, 255, 255, 0.16);
                border-color: rgba(255, 255, 255, 0.22);
            }
        </style>
    </head>
    <body class="text-slate-50 antialiased">
        <div class="min-h-screen flex flex-col items-center px-4 py-12">
            <div class="w-full max-w-6xl space-y-8">
                <header class="glass rounded-3xl border border-white/10 shadow-glass p-8">
                    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                        <div>
                            <h1 class="text-3xl md:text-4xl font-semibold">知识库管理</h1>
                            <p class="mt-2 text-slate-200 max-w-2xl leading-relaxed">集中维护常见问题、航线信息、政策与应急通知，支持快速新增/编辑/删除。</p>
                        </div>
                        <div class="flex flex-wrap gap-3">
                            <a href="/" class="inline-flex items-center gap-2 rounded-full bg-white/10 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-white/20 transition">
                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l9-9 9 9" />
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 21V9h6v12" />
                                </svg>
                                返回首页
                            </a>
                        </div>
                    </div>
                </header>

                <div class="glass rounded-3xl border border-white/10 shadow-glow p-6">
                    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                        <div class="flex flex-wrap gap-2">
                            <button class="tab tab-active rounded-full px-5 py-2 text-sm font-medium text-white/90" data-type="faqs">FAQ</button>
                            <button class="tab rounded-full px-5 py-2 text-sm font-medium text-white/70" data-type="routes">航线</button>
                            <button class="tab rounded-full px-5 py-2 text-sm font-medium text-white/70" data-type="policies">政策</button>
                            <button class="tab rounded-full px-5 py-2 text-sm font-medium text-white/70" data-type="emergencies">应急</button>
                        </div>
                        <button id="addBtn" class="rounded-full bg-tech-500 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-tech-400 transition">新增条目</button>
                    </div>

                    <div id="panel" class="mt-6"></div>
                </div>
            </div>
        </div>

        <script>
            const tabs = document.querySelectorAll('.tab');
            const panel = document.getElementById('panel');
            const addBtn = document.getElementById('addBtn');
            let currentType = 'faqs';
            let editingId = null;

            function setActive(tab) {
                tabs.forEach(t => {
                    t.classList.remove('tab-active');
                    t.classList.remove('text-white/90');
                    t.classList.add('text-white/70');
                });
                tab.classList.add('tab-active');
                tab.classList.remove('text-white/70');
                tab.classList.add('text-white/90');
            }

            function formatDate(dateStr) {
                return dateStr ? dateStr : '-';
            }

            function renderTable(type, items) {
                const columns = {
                    faqs: ['ID', '分类', '问题', '答案', '更新时间', '操作'],
                    routes: ['ID', '名称', '描述', '时长', '价格', '更新时间', '操作'],
                    policies: ['ID', '分类', '标题', '内容', '更新时间', '操作'],
                    emergencies: ['ID', '类型', '通知', '更新时间', '操作']
                };

                const headers = columns[type].map(h => `<th class="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-slate-300">${h}</th>`).join('');
                const rows = items.map(item => {
                    const actions = `
                        <button class="rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-white/90 hover:bg-white/20 transition" onclick="startEdit('${type}', '${item.id}')">编辑</button>
                        <button class="rounded-full bg-rose-500/20 px-3 py-1 text-xs font-medium text-rose-100 hover:bg-rose-500/30 transition" onclick="deleteItem('${type}', '${item.id}')">删除</button>
                    `;

                    if (type === 'faqs') {
                        return `<tr class="border-t border-white/10 hover:bg-white/5">
                            <td class="px-4 py-3 text-sm text-slate-200">${item.id}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.category}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.question}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.answer}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${formatDate(item.last_update)}</td>
                            <td class="px-4 py-3 flex gap-2">${actions}</td>
                        </tr>`;
                    }
                    if (type === 'routes') {
                        return `<tr class="border-t border-white/10 hover:bg-white/5">
                            <td class="px-4 py-3 text-sm text-slate-200">${item.id}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.name}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.description}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.duration || ''}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.price_range || ''}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${formatDate(item.last_update)}</td>
                            <td class="px-4 py-3 flex gap-2">${actions}</td>
                        </tr>`;
                    }
                    if (type === 'policies') {
                        return `<tr class="border-t border-white/10 hover:bg-white/5">
                            <td class="px-4 py-3 text-sm text-slate-200">${item.id}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.category}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.title}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.content}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${formatDate(item.last_update)}</td>
                            <td class="px-4 py-3 flex gap-2">${actions}</td>
                        </tr>`;
                    }
                    if (type === 'emergencies') {
                        return `<tr class="border-t border-white/10 hover:bg-white/5">
                            <td class="px-4 py-3 text-sm text-slate-200">${item.id}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.type}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${item.message}</td>
                            <td class="px-4 py-3 text-sm text-slate-200">${formatDate(item.last_update)}</td>
                            <td class="px-4 py-3 flex gap-2">${actions}</td>
                        </tr>`;
                    }
                }).join('');

                return `
                    <div class="mt-6">
                        <div class="overflow-x-auto rounded-3xl border border-white/10 bg-white/5 shadow-sm">
                            <table class="min-w-full text-left">
                                <thead class="bg-white/10 backdrop-blur">
                                    <tr>${headers}</tr>
                                </thead>
                                <tbody>${rows}</tbody>
                            </table>
                        </div>
                        <div id="formContainer" class="mt-6"></div>
                    </div>
                `;
            }

            function loadData(type) {
                fetch(`/api/${type}`)
                    .then(res => res.json())
                    .then(data => {
                        panel.innerHTML = renderTable(type, data);
                    });
            }

            function showAddForm(type) {
                editingId = null;
                const container = document.getElementById('formContainer');
                container.innerHTML = getFormHtml(type);
            }

            function startEdit(type, id) {
                editingId = id;
                fetch(`/api/${type}/${id}`)
                    .then(res => res.json())
                    .then(item => {
                        const container = document.getElementById('formContainer');
                        container.innerHTML = getFormHtml(type, item);
                    });
            }

            function getFormHtml(type, item = {}) {
                const values = {
                    category: item.category || '',
                    question: item.question || '',
                    answer: item.answer || '',
                    name: item.name || '',
                    description: item.description || '',
                    duration: item.duration || '',
                    price_range: item.price_range || '',
                    title: item.title || '',
                    content: item.content || '',
                    type: item.type || '',
                    message: item.message || ''
                };

                const field = (label, id, inputHtml) => `
                    <div class="flex flex-col gap-2">
                        <label class="text-sm font-medium text-slate-200">${label}</label>
                        ${inputHtml}
                    </div>
                `;

                const textInput = (id, placeholder = '') => `
                    <input id="${id}" type="text" value="${values[id]}" placeholder="${placeholder}" class="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-white placeholder:text-white/40 focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/40" />
                `;

                const textarea = (id, placeholder = '') => `
                    <textarea id="${id}" rows="3" placeholder="${placeholder}" class="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-white placeholder:text-white/40 focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/40">${values[id]}</textarea>
                `;

                const types = {
                    faqs: `
                        ${field('分类', 'category', textInput('category', '例如：登船须知'))}
                        ${field('问题', 'question', textInput('question', '请输入FAQ问题'))}
                        ${field('答案', 'answer', textarea('answer', '请输入回答内容'))}
                    `,
                    routes: `
                        ${field('名称', 'name', textInput('name', '例如：东南亚航线'))}
                        ${field('描述', 'description', textarea('description', '简要描述航线'))}
                        <div class="grid gap-4 md:grid-cols-2">
                            ${field('时长', 'duration', textInput('duration', '例如：5天4晚'))}
                            ${field('价格区间', 'price_range', textInput('price_range', '例如：¥2999-¥4999'))}
                        </div>
                    `,
                    policies: `
                        ${field('分类', 'category', textInput('category', '例如：退改政策'))}
                        ${field('标题', 'title', textInput('title', '政策标题'))}
                        ${field('内容', 'content', textarea('content', '政策内容'))}
                    `,
                    emergencies: `
                        ${field('类型', 'type', textInput('type', '例如：安全通知'))}
                        ${field('通知内容', 'message', textarea('message', '紧急通知内容'))}
                    `
                };

                const submitLabel = editingId ? '保存修改' : '新增条目';

                return `
                    <div class="glass rounded-3xl p-6 shadow-glow border border-white/10">
                        <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                            <div>
                                <h3 class="text-lg font-semibold text-white">${editingId ? '编辑' : '新增'}条目</h3>
                                <p class="mt-1 text-sm text-slate-300">完成后请点击保存以更新知识库。</p>
                            </div>
                            <div class="flex flex-wrap gap-3">
                                <button class="rounded-full bg-tech-500 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-tech-400 transition" onclick="submitForm('${type}')">${submitLabel}</button>
                                <button class="rounded-full bg-white/10 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-white/20 transition" onclick="clearForm()">取消</button>
                            </div>
                        </div>
                        <div class="mt-6 space-y-5">${types[type] || ''}</div>
                    </div>
                `;
            }

            function collectForm(type) {
                const fields = {
                    faqs: ['category', 'question', 'answer'],
                    routes: ['name', 'description', 'duration', 'price_range'],
                    policies: ['category', 'title', 'content'],
                    emergencies: ['type', 'message']
                };

                return fields[type].reduce((acc, key) => {
                    const el = document.getElementById(key);
                    if (el) acc[key] = el.value;
                    return acc;
                }, {});
            }

            function submitForm(type) {
                const payload = collectForm(type);
                const url = editingId ? `/api/${type}/${editingId}` : `/api/${type}`;
                const method = editingId ? 'PUT' : 'POST';

                fetch(url, {
                    method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                }).then(() => {
                    loadData(type);
                    clearForm();
                });
            }

            function clearForm() {
                const container = document.getElementById('formContainer');
                if (container) container.innerHTML = '';
                editingId = null;
            }

            function deleteItem(type, id) {
                if (!confirm('确认删除该条目？')) return;
                fetch(`/api/${type}/${id}`, { method: 'DELETE' }).then(() => loadData(type));
            }

            tabs.forEach(tab => {
                tab.addEventListener('click', () => {
                    setActive(tab);
                    currentType = tab.getAttribute('data-type');
                    loadData(currentType);
                    clearForm();
                });
            });

            addBtn.addEventListener('click', () => showAddForm(currentType));

            loadData(currentType);
        </script>
    </body>
    </html>
    """
    return html


def find_item_by_id(data_list, item_id):
    for item in data_list:
        if item.get('id') == item_id:
            return item
    return None


@app.route('/api/<data_type>')
def list_items(data_type):
    if data_type == 'faqs':
        return jsonify(faqs)
    if data_type == 'routes':
        return jsonify(routes)
    if data_type == 'policies':
        return jsonify(policies)
    if data_type == 'emergencies':
        return jsonify(emergencies)
    return jsonify([]), 404


@app.route('/api/<data_type>/<item_id>')
def get_item(data_type, item_id):
    collection = {
        'faqs': faqs,
        'routes': routes,
        'policies': policies,
        'emergencies': emergencies
    }.get(data_type, [])

    item = find_item_by_id(collection, item_id)
    if not item:
        return jsonify({}), 404
    return jsonify(item)


@app.route('/api/<data_type>', methods=['POST'])
def add_item(data_type):
    payload = request.json
    if not payload:
        return jsonify({"error": "缺少请求体"}), 400

    collection, path = {
        'faqs': (faqs, FAQ_FILE),
        'routes': (routes, ROUTES_FILE),
        'policies': (policies, POLICIES_FILE),
        'emergencies': (emergencies, EMERGENCIES_FILE)
    }.get(data_type, (None, None))

    if collection is None:
        return jsonify({"error": "未知类型"}), 400

    new_item = {**payload}
    new_item['id'] = f"{data_type}_{len(collection) + 1:03d}"
    new_item['last_update'] = datetime.utcnow().strftime('%Y-%m-%d')
    collection.append(new_item)
    save_json(path, collection)
    return jsonify(new_item), 201


@app.route('/api/<data_type>/<item_id>', methods=['PUT'])
def update_item(data_type, item_id):
    payload = request.json
    if not payload:
        return jsonify({"error": "缺少请求体"}), 400

    collection, path = {
        'faqs': (faqs, FAQ_FILE),
        'routes': (routes, ROUTES_FILE),
        'policies': (policies, POLICIES_FILE),
        'emergencies': (emergencies, EMERGENCIES_FILE)
    }.get(data_type, (None, None))

    if collection is None:
        return jsonify({"error": "未知类型"}), 400

    item = find_item_by_id(collection, item_id)
    if not item:
        return jsonify({"error": "未找到"}), 404

    item.update(payload)
    item['last_update'] = datetime.utcnow().strftime('%Y-%m-%d')
    save_json(path, collection)
    return jsonify(item)


@app.route('/api/<data_type>/<item_id>', methods=['DELETE'])
def delete_item(data_type, item_id):
    collection, path = {
        'faqs': (faqs, FAQ_FILE),
        'routes': (routes, ROUTES_FILE),
        'policies': (policies, POLICIES_FILE),
        'emergencies': (emergencies, EMERGENCIES_FILE)
    }.get(data_type, (None, None))

    if collection is None:
        return jsonify({"error": "未知类型"}), 400

    item = find_item_by_id(collection, item_id)
    if not item:
        return jsonify({"error": "未找到"}), 404

    collection.remove(item)
    save_json(path, collection)
    return jsonify({"ok": True})


@app.route('/api/faq/search')
def search_faq():
    q = request.args.get('q', '')
    hits = keyword_search(faqs, q, ['question', 'answer', 'keywords', 'category'])
    return jsonify(hits[:5])


@app.route('/api/faq/add', methods=['POST'])
def add_faq():
    payload = request.json
    if not payload:
        return jsonify({"error": "缺少请求体"}), 400

    new_item = {
        "id": f"faq_{len(faqs) + 1:03d}",
        "category": payload.get('category', '未分类'),
        "question": payload.get('question', ''),
        "answer": payload.get('answer', ''),
        "keywords": payload.get('keywords', []),
        "last_update": datetime.utcnow().strftime('%Y-%m-%d')
    }
    faqs.append(new_item)
    save_json(FAQ_FILE, faqs)
    return jsonify(new_item), 201


@app.route('/logs')
def logs_page():
    html = """
    <!DOCTYPE html>
    <html lang="zh">
    <head>
      <meta charset="UTF-8" />
      <title>对话日志 & 数据分析</title>
      <script src="https://cdn.tailwindcss.com"></script>
      <script>
        tailwind.config = {
          theme: {
            extend: {
              colors: {
                brand: {
                  50: '#eef2ff',
                  100: '#e0e7ff',
                  200: '#c7d2fe',
                  300: '#a5b4fc',
                  400: '#818cf8',
                  500: '#6366f1',
                  600: '#4f46e5',
                  700: '#4338ca',
                  800: '#3730a3',
                  900: '#312e81'
                }
              }
            }
          }
        }
      </script>
    </head>
    <body class="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 text-slate-100">
      <div class="min-h-screen flex items-center justify-center px-4 py-10">
        <div class="w-full max-w-6xl">
          <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-6 mb-8">
            <div>
              <h1 class="text-3xl font-semibold tracking-tight">对话日志 &amp; 数据分析</h1>
              <p class="mt-2 text-slate-300 max-w-2xl">
                实时展示咨询量、自动解决率、转人工率与响应时长，支持关键词检索和详情查看。
              </p>
            </div>
            <div class="flex gap-3">
              <a href="/" class="inline-flex items-center gap-2 rounded-xl bg-slate-800/60 px-4 py-2 text-sm font-medium text-slate-100 shadow-sm shadow-black/20 transition hover:bg-brand-600 hover:text-white">
                <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M3 12L12 3l9 9" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M9 21V9h6v12" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
                返回首页
              </a>
            </div>
          </header>

          <div class="grid gap-5 md:grid-cols-4">
            <div class="rounded-2xl bg-slate-900/60 p-6 backdrop-blur border border-white/10 shadow-lg hover:-translate-y-1 transition">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-sm font-medium uppercase tracking-wide text-slate-300">总咨询量</p>
                  <p class="mt-3 text-3xl font-semibold text-white" id="stat_total">--</p>
                </div>
                <div class="rounded-full bg-brand-500/20 p-3">
                  <svg class="h-6 w-6 text-brand-100" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 12h18" stroke-linecap="round" stroke-linejoin="round" />
                    <path d="M3 6h18" stroke-linecap="round" stroke-linejoin="round" />
                    <path d="M3 18h18" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </div>
              </div>
              <p class="mt-4 text-xs text-slate-400">当前筛选范围内的消息总量。</p>
            </div>

            <div class="rounded-2xl bg-slate-900/60 p-6 backdrop-blur border border-white/10 shadow-lg hover:-translate-y-1 transition">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-sm font-medium uppercase tracking-wide text-slate-300">自动解决率</p>
                  <p class="mt-3 text-3xl font-semibold text-white" id="stat_resolved">--%</p>
                </div>
                <div class="rounded-full bg-brand-500/20 p-3">
                  <svg class="h-6 w-6 text-brand-100" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M9 12l2 2 4-4" stroke-linecap="round" stroke-linejoin="round" />
                    <path d="M21 12c0 4.97-4.03 9-9 9s-9-4.03-9-9 4.03-9 9-9 9 4.03 9 9z" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </div>
              </div>
              <p class="mt-4 text-xs text-slate-400">机器人自动回答且无需人工介入的占比。</p>
            </div>

            <div class="rounded-2xl bg-slate-900/60 p-6 backdrop-blur border border-white/10 shadow-lg hover:-translate-y-1 transition">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-sm font-medium uppercase tracking-wide text-slate-300">人工转接率</p>
                  <p class="mt-3 text-3xl font-semibold text-white" id="stat_transfer">--%</p>
                </div>
                <div class="rounded-full bg-brand-500/20 p-3">
                  <svg class="h-6 w-6 text-brand-100" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M17 16l4-4-4-4" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M7 8v8" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M3 12h14" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </div>
              </div>
              <p class="mt-4 text-xs text-slate-400">用户请求转人工的占比。</p>
            </div>

            <div class="rounded-2xl bg-slate-900/60 p-6 backdrop-blur border border-white/10 shadow-lg hover:-translate-y-1 transition">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-sm font-medium uppercase tracking-wide text-slate-300">平均响应(ms)</p>
                  <p class="mt-3 text-3xl font-semibold text-white" id="stat_time">--</p>
                </div>
                <div class="rounded-full bg-brand-500/20 p-3">
                  <svg class="h-6 w-6 text-brand-100" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 8v4l3 3" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </div>
              </div>
              <p class="mt-4 text-xs text-slate-400">响应速度，越低越流畅。</p>
            </div>
          </div>

          <section class="mt-10 bg-slate-900/40 rounded-2xl p-6 border border-white/10 shadow-inner">
            <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div>
                <h2 class="text-xl font-semibold">日志明细</h2>
                <p class="text-sm text-slate-400">支持按关键词过滤（用户/机器人内容）。</p>
              </div>
              <div class="flex items-center gap-2">
                <input id="q" type="text" placeholder="搜索日志..." class="w-full md:w-64 rounded-xl border border-white/10 bg-slate-950/40 px-4 py-2 text-sm text-slate-100 focus:border-brand-400 focus:outline-none" />
                <button id="refresh" class="rounded-xl bg-brand-500 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-brand-400 transition">刷新</button>
              </div>
            </div>

            <div class="mt-6 overflow-x-auto">
              <table class="w-full text-left text-sm text-slate-200">
                <thead class="bg-slate-900/60">
                  <tr>
                    <th class="px-4 py-3">时间</th>
                    <th class="px-4 py-3">用户消息</th>
                    <th class="px-4 py-3">机器人回复</th>
                    <th class="px-4 py-3">耗时(ms)</th>
                    <th class="px-4 py-3">转人工</th>
                    <th class="px-4 py-3">已解决</th>
                  </tr>
                </thead>
                <tbody id="logTable" class="divide-y divide-white/5"></tbody>
              </table>
            </div>
          </section>
        </div>
      </div>

      <script>
        const qInput = document.getElementById('q');
        const logTable = document.getElementById('logTable');
        const refreshBtn = document.getElementById('refresh');

        async function loadLogs() {
          const q = qInput.value.trim();
          const url = '/api/logs' + (q ? ('?q=' + encodeURIComponent(q)) : '');
          const res = await fetch(url);
          const data = await res.json();

          document.getElementById('stat_total').textContent = data.stats.total;
          document.getElementById('stat_resolved').textContent = data.stats.resolved_rate + '%';
          document.getElementById('stat_transfer').textContent = data.stats.transfer_rate + '%';
          document.getElementById('stat_time').textContent = data.stats.avg_response_time.toFixed(0);

          logTable.innerHTML = data.logs.map(log => `
            <tr class="hover:bg-white/5">
              <td class="px-4 py-3">${log.timestamp}</td>
              <td class="px-4 py-3">${log.user_message}</td>
              <td class="px-4 py-3">${log.bot_response}</td>
              <td class="px-4 py-3">${log.response_time_ms}</td>
              <td class="px-4 py-3">${log.transferred ? '是' : '否'}</td>
              <td class="px-4 py-3">${log.resolved ? '是' : '否'}</td>
            </tr>
          `).join('');
        }

        refreshBtn.addEventListener('click', loadLogs);
        qInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') loadLogs(); });
        loadLogs();
      </script>
    </body>
    </html>
    """
    return html


@app.route('/api/logs')
def api_logs():
    q = request.args.get('q', '').strip().lower()
    filtered = chat_logs
    if q:
        filtered = [log for log in chat_logs if q in log['user_message'].lower() or q in log['bot_response'].lower()]

    total = len(filtered)
    if total == 0:
        stats = { 'total': 0, 'resolved_rate': 0, 'transfer_rate': 0, 'avg_response_time': 0 }
    else:
        resolved = sum(1 for log in filtered if log.get('resolved'))
        transferred = sum(1 for log in filtered if log.get('transferred'))
        avg_time = sum(log.get('response_time_ms', 0) for log in filtered) / total
        stats = {
            'total': total,
            'resolved_rate': round(resolved / total * 100, 1),
            'transfer_rate': round(transferred / total * 100, 1),
            'avg_response_time': round(avg_time, 1)
        }

    return jsonify({ 'stats': stats, 'logs': list(reversed(filtered)) })


@app.route('/settings')
def settings_page():
    html = """
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>系统设置</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script>
            tailwind.config = {
                theme: {
                    extend: {
                        colors: {
                            tech: {
                                50: '#e8f2ff',
                                100: '#cfe3ff',
                                300: '#6ea8ff',
                                500: '#2d6bff',
                                700: '#1b4ee6'
                            }
                        },
                        boxShadow: {
                            glass: '0 25px 60px rgba(0, 0, 0, 0.35)',
                            glow: '0 0 0 1px rgba(255, 255, 255, 0.15), 0 18px 40px rgba(0, 0, 0, 0.35)'
                        }
                    }
                }
            };
        </script>
        <style>
            body {
                background: radial-gradient(circle at top, rgba(45, 107, 255, 0.28), transparent 55%),
                            radial-gradient(circle at 80% 70%, rgba(99, 102, 241, 0.18), transparent 60%),
                            #040611;
                min-height: 100vh;
            }

            .glass {
                background: rgba(255, 255, 255, 0.06);
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                border: 1px solid rgba(255, 255, 255, 0.12);
            }
        </style>
    </head>
    <body class="text-slate-50 antialiased">
        <div class="min-h-screen flex flex-col items-center px-4 py-12">
            <div class="w-full max-w-6xl space-y-8">
                <header class="glass rounded-3xl border border-white/10 shadow-glow p-8">
                    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                        <div>
                            <h1 class="text-3xl md:text-4xl font-semibold">系统设置</h1>
                            <p class="mt-2 text-slate-200 max-w-2xl leading-relaxed">配置转人工、日志保留与知识库刷新等系统运行参数。</p>
                        </div>
                        <a href="/" class="inline-flex items-center gap-2 rounded-full bg-white/10 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-white/20 transition">
                            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l9-9 9 9" />
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 21V9h6v12" />
                            </svg>
                            返回首页
                        </a>
                    </div>
                </header>

                <main class="glass rounded-3xl border border-white/10 shadow-glow p-8">
                    <div class="grid gap-6 lg:grid-cols-2">
                        <section class="space-y-5">
                            <div class="glass rounded-2xl p-6 border border-white/10">
                                <h2 class="text-lg font-semibold text-white">转人工通知</h2>
                                <p class="mt-1 text-sm text-slate-300">当用户请求人工帮助时，可触发通知或日志提醒。</p>
                                <div class="mt-4 space-y-4">
                                    <div class="flex items-center justify-between">
                                        <span class="text-sm text-slate-200">启用通知</span>
                                        <input id="enableTransferNotification" type="checkbox" class="h-5 w-5 rounded border-white/20 bg-white/10 text-tech-400 focus:ring-tech-400" />
                                    </div>
                                    <div class="grid gap-4 md:grid-cols-2">
                                        <div class="flex flex-col gap-2">
                                            <label class="text-sm text-slate-200">通知邮箱</label>
                                            <input id="notificationEmail" type="email" placeholder="admin@example.com" class="rounded-2xl border border-white/15 bg-white/5 px-4 py-2 text-sm text-white placeholder:text-white/40 focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/30" />
                                        </div>
                                        <div class="flex flex-col gap-2">
                                            <label class="text-sm text-slate-200">通知方式</label>
                                            <select id="notificationMethod" class="rounded-2xl border border-white/15 bg-white/5 px-4 py-2 text-sm text-white focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/30">
                                                <option value="email">邮件</option>
                                                <option value="console">控制台</option>
                                                <option value="both">邮件+控制台</option>
                                            </select>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div class="glass rounded-2xl p-6 border border-white/10">
                                <h2 class="text-lg font-semibold text-white">日志管理</h2>
                                <p class="mt-1 text-sm text-slate-300">设置日志保留策略与自动清理规则。</p>
                                <div class="mt-4 space-y-4">
                                    <div class="flex items-center gap-4">
                                        <div class="flex-1">
                                            <label class="text-sm text-slate-200">日志保留天数</label>
                                            <input id="logRetentionDays" type="number" min="1" max="365" value="30" class="mt-1 w-full rounded-2xl border border-white/15 bg-white/5 px-4 py-2 text-sm text-white focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/30" />
                                        </div>
                                        <div class="flex items-center gap-3">
                                            <span class="text-sm text-slate-200">自动清理</span>
                                            <input id="autoCleanLogs" type="checkbox" checked class="h-5 w-5 rounded border-white/20 bg-white/10 text-tech-400 focus:ring-tech-400" />
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </section>

                        <section class="space-y-5">
                            <div class="glass rounded-2xl p-6 border border-white/10">
                                <h2 class="text-lg font-semibold text-white">知识库刷新</h2>
                                <p class="mt-1 text-sm text-slate-300">自动同步最新内容，确保AI答复基于最新知识。</p>
                                <div class="mt-4 space-y-4">
                                    <div class="flex items-center justify-between">
                                        <span class="text-sm text-slate-200">启用自动刷新</span>
                                        <input id="autoRefreshKB" type="checkbox" class="h-5 w-5 rounded border-white/20 bg-white/10 text-tech-400 focus:ring-tech-400" />
                                    </div>
                                    <div class="flex items-center gap-3">
                                        <span class="text-sm text-slate-200">刷新间隔</span>
                                        <input id="refreshInterval" type="number" min="10" max="3600" value="60" class="w-24 rounded-2xl border border-white/15 bg-white/5 px-4 py-2 text-sm text-white focus:border-tech-400 focus:outline-none focus:ring-2 focus:ring-tech-500/30" />
                                        <span class="text-sm text-slate-200">分钟</span>
                                    </div>
                                </div>
                            </div>

                            <div class="glass rounded-2xl p-6 border border-white/10">
                                <h2 class="text-lg font-semibold text-white">系统状态</h2>
                                <div class="mt-4 grid gap-4 md:grid-cols-3">
                                    <div class="flex flex-col items-center gap-2">
                                        <div class="flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500/20">
                                            <svg class="w-6 h-6 text-emerald-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4" />
                                            </svg>
                                        </div>
                                        <p class="text-sm font-medium text-white">服务状态</p>
                                        <p class="text-xs text-emerald-200">正常运行</p>
                                    </div>
                                    <div class="flex flex-col items-center gap-2">
                                        <div class="flex h-12 w-12 items-center justify-center rounded-full bg-blue-500/20">
                                            <svg class="w-6 h-6 text-blue-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
                                            </svg>
                                        </div>
                                        <p class="text-sm font-medium text-white">响应时间</p>
                                        <p class="text-xs text-blue-200">< 500ms</p>
                                    </div>
                                    <div class="flex flex-col items-center gap-2">
                                        <div class="flex h-12 w-12 items-center justify-center rounded-full bg-purple-500/20">
                                            <svg class="w-6 h-6 text-purple-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4" />
                                            </svg>
                                        </div>
                                        <p class="text-sm font-medium text-white">数据同步</p>
                                        <p class="text-xs text-purple-200">已同步</p>
                                    </div>
                                </div>
                            </div>
                        </section>
                    </div>

                    <div class="mt-8 flex justify-center">
                        <button onclick="saveSettings()" class="rounded-full bg-gradient-to-r from-tech-500 to-tech-700 px-10 py-3 text-sm font-semibold text-white shadow-sm hover:from-tech-600 hover:to-tech-800 transition transform hover:scale-[1.02] focus:outline-none focus:ring-2 focus:ring-tech-400/40">
                            保存设置
                        </button>
                    </div>
                </main>
            </div>
        </div>

        <script>
            function saveSettings() {
                const settings = {
                    enableTransferNotification: document.getElementById('enableTransferNotification').checked,
                    notificationEmail: document.getElementById('notificationEmail').value,
                    notificationMethod: document.getElementById('notificationMethod').value,
                    logRetentionDays: document.getElementById('logRetentionDays').value,
                    autoCleanLogs: document.getElementById('autoCleanLogs').checked,
                    autoRefreshKB: document.getElementById('autoRefreshKB').checked,
                    refreshInterval: document.getElementById('refreshInterval').value
                };

                // 这里可以发送到后端保存设置
                console.log('保存设置:', settings);
                alert('设置已保存！（当前为演示，实际需后端支持）');
            }

            document.addEventListener('DOMContentLoaded', function() {
                // 可以从后端加载当前设置
                console.log('加载设置...');
            });
        </script>
    </body>
    </html>
    """
    return html


@app.route('/api/response', methods=['POST'])
def api_response():
    """API接口：获取智能客服响应"""
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'Missing message parameter'}), 400

    user_message = data['message'].strip()
    if not user_message:
        return jsonify({'error': 'Empty message'}), 400

    # 简单的关键词匹配逻辑（可以替换为更复杂的意图识别）
    response = get_response(user_message)
    response_time = len(user_message) * 10  # 模拟响应时间

    # 记录对话日志
    record_chat_log(user_message, response, response_time, False, True)  # 假设都解决，未转接

    return jsonify({
        'response': response,
        'response_time_ms': response_time,
        'resolved': True,
        'transferred': False
    })


@app.route('/api/chat/log', methods=['POST'])
def api_chat_log():
    """API接口：记录对话日志"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Missing data'}), 400

    required_fields = ['user_message', 'bot_response', 'response_time_ms', 'transferred', 'resolved']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing {field} parameter'}), 400

    record_chat_log(
        data['user_message'],
        data['bot_response'],
        data['response_time_ms'],
        data['transferred'],
        data['resolved']
    )

    return jsonify({'status': 'success'})


@app.route('/api/intent/classify', methods=['POST'])
def api_intent_classify():
    """API接口：意图识别分类"""
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'Missing message parameter'}), 400

    user_message = data['message'].strip().lower()

    # 简单的意图分类逻辑（可以替换为机器学习模型）
    intents = {
        'faq': ['什么', '怎么', '如何', '为什么', '价格', '费用', '时间', '地点'],
        'booking': ['预订', '订票', '购买', '报名', '注册'],
        'route': ['航线', '路线', '目的地', '港口', '行程'],
        'policy': ['政策', '规定', '规则', '条款', '退款', '取消'],
        'emergency': ['紧急', '事故', '医疗', '安全', '帮助']
    }

    classified_intent = 'general'
    confidence = 0.0

    for intent, keywords in intents.items():
        matches = sum(1 for keyword in keywords if keyword in user_message)
        if matches > 0:
            current_confidence = min(matches / len(keywords), 1.0)
            if current_confidence > confidence:
                confidence = current_confidence
                classified_intent = intent

    return jsonify({
        'intent': classified_intent,
        'confidence': round(confidence, 2),
        'message': data['message']
    })


if __name__ == '__main__':
    app.run(debug=True)
