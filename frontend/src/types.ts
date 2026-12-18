export type Channel = 'group' | 'wan' | 'yan' | 'liu';
export type AgentRole = Exclude<Channel, 'group'>;

export const AGENT_ROLES: AgentRole[] = ['wan', 'yan', 'liu'];

export const names: Record<Channel, string> = {
  group: '大家一起',
  wan: '小婉',
  yan: '小研',
  liu: '小柳',
};

export const companionPortraits: Record<AgentRole, string> = {
  wan: '/static/avatars/wan-v1.png',
  yan: '/static/avatars/yan-v3.png',
  liu: '/static/avatars/liu-v6.png',
};

export const LEGACY_NAMES: Record<AgentRole, string> = {
  wan: '小婉',
  yan: '小研',
  liu: '小柳',
};

const LEGACY_TO_DISPLAY: Record<string, string> = {
  大家一起: names.group,
  原有故事: names.group,
  联合调查: names.group,
  '多 Agent 群组会话': names.group,
  小婉: names.wan,
  小研: names.yan,
  小柳: names.liu,
  'Agent A · 小婉': names.wan,
  'Agent B · 小研': names.yan,
  'Agent C · 小柳': names.liu,
};

export function formatChannelTitle(channel: Channel, rawTitle?: string): string {
  const trimmed = (rawTitle || '').trim();
  if (!trimmed) return names[channel];
  return LEGACY_TO_DISPLAY[trimmed] || trimmed;
}

export function displaySpeakerName(raw?: string, fallbackChannel: Channel = 'group'): string {
  const trimmed = (raw || '').trim();
  if (!trimmed) return names[fallbackChannel];
  return LEGACY_TO_DISPLAY[trimmed] || trimmed;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  speaker?: string;
  created_at: number;
  pending?: boolean;
}

export interface Auth {
  enabled: boolean;
  logged_in: boolean;
  username: string;
  scope: string;
  registration_mode: 'closed' | 'invite' | 'open';
}

export interface Profile {
  title: string;
  avatar: string;
  display_avatar?: string;
  default_avatar?: string;
}

export interface Activity {
  preview?: string;
  updated_at?: number;
  incoming_at?: number;
  unread?: number;
}

export interface Story {
  id: string;
  title: string;
  avatar: string;
  channels: Partial<Record<Channel, Profile>>;
  activity: Partial<Record<Channel, Activity>>;
}

export interface ModelConfig {
  base_url: string;
  model: string;
  api_key: string;
  temperature: number;
  max_tokens: number;
  embedding_model?: string;
  api_key_masked?: string;
}

export interface Settings extends ModelConfig {
  inherit_model: boolean;
  purpose: string;
  persona: string;
  relationship: string;
  public_persona: string;
  base_voice: string;
  reply_mode: 'text' | 'voice';
  goal_mode: boolean;
  speech_enabled: boolean;
  speech_configured: boolean;
  adult_mode: boolean;
}

export interface McpKey {
  id: string;
  label: string;
  scopes: string[];
  expires_at: number;
  revoked: number;
  daily_limit: number;
  calls: number;
  daily_tokens: number;
  used_tokens: number;
  reserved_tokens: number;
  estimated_calls: number;
}
