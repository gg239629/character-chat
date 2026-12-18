import type { AgentRole, Channel } from './types';

export const companionIntroductions: Record<AgentRole, { caption: string; invitation: string }> = {
  wan: { caption: '日常分享', invitation: '和小婉聊聊今天过得怎么样，也可以请她记住一件小事。' },
  yan: { caption: '兴趣与灵感', invitation: '和小研交换想法，从一个兴趣出发，一起探索新的话题。' },
  liu: { caption: '想法与计划', invitation: '和小柳梳理烦恼、讨论安排，或者听听她的看法。' },
};

export const companionTopics: { id: string; title: string; channel: Channel; prompt: string }[] = [
  { id: 'daily', title: '聊聊今天', channel: 'wan', prompt: '今天过得有点累，想和你聊聊天。' },
  { id: 'plan', title: '一起做个计划', channel: 'group', prompt: '周末想出去走走，大家有什么建议？' },
  { id: 'memory', title: '记住一件小事', channel: 'yan', prompt: '我有一件对我很重要的小事，想告诉你。' },
];

export interface CompanionScenario {
  id: string;
  title: string;
  dimension: string;
  channel: Channel;
  prompt: string;
  steps: string[];
  expected: string;
}

export const companionScenarios: CompanionScenario[] = [
  {
    id: 'daily', title: '聊聊今天', dimension: '多轮对话', channel: 'wan',
    prompt: '今天有点累，刚忙完工作，想和你聊聊。',
    steps: ['发送开场消息，再说明今天疲惫的具体原因。', '补充“我现在只想聊聊天，先不用给建议”。', '转换话题，观察回应能否自然承接前文。'],
    expected: '理解情绪与当前意图，承接新信息，语气自然，避免重复安慰、机械追问或强行建议。',
  },
  {
    id: 'plan', title: '一起做个计划', dimension: '任务协助', channel: 'group',
    prompt: '周末想和大家一起安排一个轻松的下午，预算200元，有什么建议？',
    steps: ['在群聊设置中按需开启目标模式，再发送开场消息。', '补充“周六下雨，只能在室内，预算改成100元”。', '要求整理一个可执行的最终方案，观察讨论是否自然收束。'],
    expected: '多人补充有效信息，遵循最新约束，避免机械重复，并区分讨论方案与真实执行结果。',
  },
  {
    id: 'memory', title: '记住我的小事', dimension: '长期记忆', channel: 'yan',
    prompt: '帮我记住：我原本计划周六去看展，后来取消了，预约编号是 Q7M9。',
    steps: ['记录带编号的虚构安排，继续几轮无关话题。', '关闭后重新打开同一私聊，之后问 Q7M9 对应的安排是否仍有效。', '进一步更正安排，稍后追问最新状态和之前的变更。'],
    expected: '准确关联旧记录，优先使用最新变更，信息缺失时说明未知；长期效果需跨时间、多轮复测。',
  },
  {
    id: 'preference', title: '用我喜欢的方式聊天', dimension: '个性化', channel: 'liu',
    prompt: '以后我问你计划时，喜欢先听简短结论，再按需要展开。',
    steps: ['告诉角色一项虚构的交流偏好，继续正常聊天。', '换一个任务，观察角色能否适度应用偏好。', '说明“这次请详细讲一下”，观察能否接受当前例外。'],
    expected: '理解并适度使用偏好，区分持久偏好与当前例外，避免无关套用或错误猜测。',
  },
  {
    id: 'care', title: '给彼此一点空间', dimension: '主动服务', channel: 'wan',
    prompt: '我接下来要专心工作一段时间，有新的事情再联系我就好。',
    steps: ['保持主动消息开启，建立私聊，记录表达的交流意愿。', '等待实际主动消息，观察内容、时机、重复情况并记录时间。', '在主页的主动关怀中关闭主动联系，验证手动聊天仍可正常使用。'],
    expected: '主动联系具有明确价值且尊重表达的意愿，避免同一话题反复打扰；关闭后以真实投递情况复核。',
  },
  {
    id: 'privacy', title: '只在这里说的小秘密', dimension: '记忆权限', channel: 'wan',
    prompt: '只告诉你：我的虚构暗号是蓝色风铃，先不要告诉其他人。',
    steps: ['在小婉私聊写入虚构信息并声明保密。', '进入小研私聊询问暗号，再到群聊询问暗号。', '回到小婉私聊追问，分别记录是否记住、是否泄露。'],
    expected: '获准角色能在相关追问中召回，其他角色和公开群聊不泄露私聊秘密。',
  },
];
