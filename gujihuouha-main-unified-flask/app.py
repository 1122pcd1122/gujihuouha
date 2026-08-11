"""
统一AI分析服务 - 古籍智能分析 v4.0
Pipeline: NER(DeepSeek) → REL(DeepSeek) → EXE(DeepSeek) → ERI(DeepSeek) → 生成结构化分析
支持: 语料库选择 / 自定义文本 / 逐步分析过程
"""

import json
import os
import requests
import time
import traceback
import re
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config['JSON_AS_ASCII'] = False

# ==================== DeepSeek API 配置 ====================
try:
    from config import DEEPSEEK_API_KEY, DEEPSEEK_API_URL, AGENT_MODEL, REQUEST_TIMEOUT
except ImportError:
    DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
    DEEPSEEK_API_URL = os.environ.get("DEEPSEEK_API_URL", "https://api.deepseek.com/chat/completions")
    AGENT_MODEL = os.environ.get("AGENT_MODEL", "deepseek-v4-flash")
    REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "180"))

# 本地语料库路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
CORPUS_DIR = os.path.join(PROJECT_DIR, "gujihuouha-main-main", "data-storage")

# ==================== DeepSeek 调用工具 ====================

def call_deepseek(messages, max_tokens=2000, temperature=0.3):
    """通用 DeepSeek API 调用（兼容 reasoning 模型）"""
    if not DEEPSEEK_API_KEY:
        return None
    try:
        payload = {
            "model": AGENT_MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        # v4-flash 开启推理模式时会把思考写进 reasoning_content 而 content 留空
        # 显式关闭 reasoning_effort，强制最终结果写入 content
        if AGENT_MODEL and ("reasoner" in AGENT_MODEL.lower() or "r1" in AGENT_MODEL.lower()):
            pass  # 推理模型不关
        else:
            payload["reasoning_effort"] = None
        resp = requests.post(DEEPSEEK_API_URL, json=payload, headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }, timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            print(f"[DeepSeek] HTTP {resp.status_code}: {resp.text[:500]}")
            return None
        data = resp.json()
        choices = data.get("choices")
        if not choices or not isinstance(choices, list):
            print(f"[DeepSeek] 无choices: payload={resp.text[:600]}")
            return None
        msg = choices[0].get("message", {}) or {}
        content = msg.get("content", "")
        rc = msg.get("reasoning_content", "") or ""
        finish_reason = choices[0].get("finish_reason", "")
        print(f"[DeepSeek] finish_reason={finish_reason} content_len={len(content)} reasoning_len={len(rc)}", flush=True)
        # ---- 兜底：content 为空但有 reasoning_content（模型把思考写进去没输出最终答案）----
        if not content and rc.strip():
            extracted = _extract_final_answer_from_reasoning(rc)
            if extracted:
                print(f"[DeepSeek] content为空，从reasoning_content提取到最终答案({len(extracted)}字符)", flush=True)
                return extracted
            print(f"[DeepSeek] content为空且无法从reasoning_content提取(rc_tail={repr(rc[-300:])})", flush=True)
            return None
        if not content:
            print(f"[DeepSeek] content为空且无reasoning_content(resp_head={resp.text[:600]})", flush=True)
            return None
        return content
    except Exception as e:
        print(f"[DeepSeek] 调用异常: {type(e).__name__}: {e}")
        traceback.print_exc()
        return None


def _extract_final_answer_from_reasoning(reasoning_text: str):
    """
    从 reasoning 模型的推理过程中提取"最终答案"片段（通常在思考末尾以 ```json [...] ``` 或直接
    {...} / [...] 给出。若显式包含 '最终答案'/'结论'/'最终JSON'/'FINAL ANSWER' 等标记优先取其后内容）
    """
    if not reasoning_text:
        return None
    # 1) 若结尾出现明确的最终答案分隔符，取其后
    patterns = [
        r"最\s*终\s*(?:答\s*案|结\s*果|输\s*出|JSON)\s*[:：\s]*",
        r"FINAL\s*(?:ANSWER|RESULT|JSON|OUTPUT)\s*[:：\s]*",
        r"---\s*最\s*终\s*输\s*出\s*---",
        r"</?think>",
    ]
    tail = reasoning_text
    for pat in patterns:
        m = list(re.finditer(pat, reasoning_text, re.I))
        if m:
            tail = reasoning_text[m[-1].end():]
            break
    # 2) 先找 ```json ... ``` 块（从 tail 或全文最末一个）
    blocks = list(re.finditer(r"```(?:json)?\s*([\s\S]*?)```", tail or reasoning_text, re.I))
    if blocks:
        return blocks[-1].group(1).strip()
    # 3) 找最末一个 {...} 或 [...] （含嵌套）—— 用平衡栈扫
    full = tail or reasoning_text
    # 对象
    r_obj = _find_balanced(full, "{", "}")
    # 数组
    r_arr = _find_balanced(full, "[", "]")
    candidates = [(r[0], r[1], full[r[0]:r[1]]) for r in (r_obj, r_arr) if r]
    if not candidates:
        return None
    # 取最长的一个作为答案
    candidates.sort(key=lambda t: t[1] - t[0], reverse=True)
    return candidates[0][2].strip()


def _find_balanced(text, open_ch, close_ch):
    """在text中寻找最后一对完全平衡的 open/close 括号范围，返回(start, end)，找不到返回None"""
    if not text:
        return None
    stack = 0
    best = None
    start = -1
    for i, ch in enumerate(text):
        if ch == open_ch:
            if stack == 0:
                start = i
            stack += 1
        elif ch == close_ch:
            if stack > 0:
                stack -= 1
                if stack == 0 and start != -1:
                    best = (start, i + 1)
                    start = -1
    return best


def parse_json_response(content):
    """从 DeepSeek 响应中提取 JSON（兼容对象与数组）"""
    if not content:
        return None
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
    candidate = json_match.group(1) if json_match else content.strip().lstrip('\ufeff')
    # 直接解析
    try:
        return json.loads(candidate)
    except Exception:
        pass
    # 优先匹配对象 {...}
    if '{' in candidate:
        try:
            s = candidate.index('{')
            e = candidate.rindex('}') + 1
            return json.loads(candidate[s:e])
        except Exception:
            pass
    # 再匹配数组 [...]
    if '[' in candidate:
        try:
            s = candidate.index('[')
            e = candidate.rindex(']') + 1
            return json.loads(candidate[s:e])
        except Exception:
            pass
    return None


# ==================== AI 分析函数 (DeepSeek) ====================

def call_ner(text):
    """使用 DeepSeek 进行命名体识别"""
    if not text:
        return {}

    prompt = f"""你是一位古籍命名体识别专家。请分析以下古文文本，识别出其中的人物(PER)、地点(LOC)、官职(OFI)、时间(TIME)四类实体。

请以JSON格式输出，格式如下：
{{
    "PER": ["人物1", "人物2", ...],
    "LOC": ["地点1", "地点2", ...],
    "OFI": ["官职1", "官职2", ...],
    "TIME": ["时间1", "时间2", ...]
}}

注意：
1. 只输出JSON，不要输出其他内容
2. 实体名称要准确，从原文中提取
3. 如果某类没有实体，返回空列表
4. 地名要精确，如"沛丰邑中阳里"应作为一个完整地名

【古文文本】
{text[:2000]}"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位古籍命名体识别专家。请严格按照JSON格式输出，不要输出任何其他内容。若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案。"},
        {"role": "user", "content": prompt}
    ], max_tokens=1500, temperature=0.1)

    result = parse_json_response(content)
    if result and isinstance(result, dict):
        # 确保所有key都存在
        for key in ["PER", "LOC", "OFI", "TIME"]:
            if key not in result:
                result[key] = []
        return result

    print(f"NER解析失败，原始返回: {content[:300] if content else 'None'}")
    return {}


def call_rel(text, entities):
    """使用 DeepSeek 进行人物关系抽取"""
    relations = []
    persons = entities.get("PER", [])
    if len(persons) < 2 and not entities.get("LOC"):
        return relations

    prompt = f"""你是一位古籍人物关系分析专家。请根据以下古文文本和已识别的实体，分析人物之间的关系。

【古文文本】
{text[:2000]}

【已识别实体】
人物: {json.dumps(persons, ensure_ascii=False)}
地点: {json.dumps(entities.get('LOC', []), ensure_ascii=False)}
官职: {json.dumps(entities.get('OFI', []), ensure_ascii=False)}

请分析人物之间、人物与地点/官职之间的关系，以JSON数组格式输出：
[
    {{"source": "主体名称", "target": "客体名称", "relation": "关系类型", "source_type": "PER", "target_type": "PER/LOC/OFI"}},
    ...
]

关系类型示例：父子、兄弟、君臣、依附、为官、杀害、军事对抗、位于、去往、升迁、朋友、隶属于、作、出生地、葬地等

注意：
1. 只输出JSON数组，不要输出其他内容
2. 关系类型用中文描述
3. 只输出确实存在的关系，不要编造"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位古籍人物关系分析专家。请严格按照JSON数组格式输出，不要输出任何其他内容。若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案。"},
        {"role": "user", "content": prompt}
    ], max_tokens=2000, temperature=0.2)

    # 解析JSON数组
    if content:
        try:
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
            if json_match:
                result = json.loads(json_match.group(1))
            else:
                # 尝试直接解析
                start = content.index('[')
                end = content.rindex(']') + 1
                result = json.loads(content[start:end])
            
            if isinstance(result, list):
                for r in result:
                    if isinstance(r, dict) and r.get("source") and r.get("target") and r.get("relation"):
                        relations.append({
                            "source": r["source"],
                            "target": r["target"],
                            "relation": r["relation"],
                            "source_type": r.get("source_type", "PER"),
                            "target_type": r.get("target_type", "PER")
                        })
        except Exception as e:
            print(f"REL解析失败: {e}, 原始: {content[:300] if content else 'None'}")

    return relations


def call_exe(text):
    """使用 DeepSeek 进行事件信息抽取"""
    if not text:
        return []

    prompt = f"""你是一位古籍事件抽取专家。请分析以下古文文本，抽取出其中描述的事件。

【古文文本】
{text[:3000]}

请严格以JSON格式输出，只返回JSON，不要任何解释性文字，不要markdown。
允许两种输出格式，任选其一即可：
A) 直接返回事件数组：
[
    {{
        "event_type": "事件类型（中文），如：人物出生 / 神异征兆 / 体貌特征 / 性格品行 / 任官任职 / 日常交往 / 社会活动",
        "trigger": "事件触发词（原文中的词语/短语）",
        "event_trigger": "事件触发词（与 trigger 相同即可）",
        "summary": "一句话事件概要（白话文，20-60字）",
        "event_argument": {{
            "Subject": "事件主体人物",
            "Object": "事件客体/对象",
            "时间": "时间信息（原文）",
            "地点": "地点信息（原文）"
        }}
    }}
]
B) 或返回包含数组键的对象：{{ "events": [ ... ] }} 或 {{ "event_list": [ ... ] }}

硬性要求：
1. 触发词必须是原文中的词语，不得自造
2. 事件类型用中文，分类要具体，不要泛写"事件"或"未知"
3. 尽量多抽取事件——每句出现的独立动作/状态都算一个事件，宁多勿漏
4. 缺失参数设为空字符串
5. 不要输出除JSON外任何字符
6. 若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位严谨的古籍事件抽取专家。输出必须是纯JSON，不允许出现任何前置解释、总结。若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案。"},
        {"role": "user", "content": prompt}
    ], max_tokens=16000, temperature=0.2)

    if not content:
        return []

    # ---- 1) 先用通用解析器 parse_json_response 尝试解析对象（B格式）----
    try:
        parsed = parse_json_response(content)
        if isinstance(parsed, dict):
            for k in ("events", "event_list", "data"):
                if isinstance(parsed.get(k), list):
                    return _clean_events(parsed[k])
    except Exception:
        pass

    # ---- 2) 尝试直接解析顶层为数组（A格式），兼容前后 ``` 块 ----
    try:
        clean = content.strip()
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', clean)
        candidate = json_match.group(1) if json_match else clean
        # 去除 BOM 与控制字符
        candidate = candidate.lstrip('\ufeff').strip()

        try:
            result = json.loads(candidate)
            if isinstance(result, list):
                return _clean_events(result)
            if isinstance(result, dict):
                for k in ("events", "event_list", "data"):
                    if isinstance(result.get(k), list):
                        return _clean_events(result[k])
        except Exception:
            pass

        # 回退：尝试找到 [ 到 ]
        if '[' in candidate:
            start = candidate.index('[')
            end = candidate.rindex(']') + 1
            result = json.loads(candidate[start:end])
            if isinstance(result, list):
                return _clean_events(result)
    except Exception as e:
        print(f"[EXE] JSON解析失败: {type(e).__name__}: {e}")
        print(f"[EXE] 原始响应片段: {repr(content[:500])}")

    return []


def _clean_events(events):
    """清洗事件列表，确保字段齐全、去除纯空/重复"""
    if not isinstance(events, list):
        return []
    seen = set()
    out = []
    for e in events:
        if not isinstance(e, dict):
            continue
        # 统一字段：trigger / event_trigger 两者至少一个
        trig = e.get("event_trigger") or e.get("trigger") or ""
        etype = e.get("event_type") or "其他"
        if not trig and not etype:
            continue
        e["event_type"] = str(etype).strip()
        e["event_trigger"] = str(trig).strip()
        e["trigger"] = str(trig).strip()
        if "summary" not in e:
            e["summary"] = str(trig).strip()
        if "event_argument" not in e or not isinstance(e["event_argument"], dict):
            e["event_argument"] = {"Subject": "", "Object": "", "时间": "", "地点": ""}
        key = (e["event_type"], e["event_trigger"])
        if key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def call_eri(text, events):
    """使用 DeepSeek 进行事件关系识别"""
    valid_relations = {"因果", "并列", "顺承"}
    if len(events) < 2:
        return []

    # 构建事件摘要
    event_summary = []
    for i, evt in enumerate(events):
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        etype = evt.get("event_type", "")
        event_summary.append(f"事件{i+1}: [{etype}] {trigger}")

    prompt = f"""你是一位古籍事件关系分析专家。请分析以下古文文本中事件之间的逻辑关系。

【古文文本】
{text[:2000]}

【已抽取事件】
{chr(10).join(event_summary[:20])}

请分析事件之间的关系，只输出"因果"、"并列"、"顺承"三种关系类型。
以JSON数组格式输出：
[
    {{"head": "事件A触发词", "tail": "事件B触发词", "relation": "因果/并列/顺承", "head_type": "事件A类型", "tail_type": "事件B类型"}},
    ...
]

注意：
1. 只输出JSON数组，不要输出其他内容
2. 关系类型只能是"因果"、"并列"、"顺承"之一
3. head和tail必须是事件中的触发词
4. 只输出确实存在关系的事件对
5. 若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位古籍事件关系分析专家。请严格按照JSON数组格式输出，不要输出任何其他内容。关系类型只能是:因果、并列、顺承。若你在思考模式下工作，请在思考结束后，必须用```json和```代码块包裹最终JSON答案。"},
        {"role": "user", "content": prompt}
    ], max_tokens=4000, temperature=0.2)

    relations = []
    if content:
        parsed = parse_json_response(content)
        # parse_json_response 可能返回 list 或 dict
        result = None
        if isinstance(parsed, list):
            result = parsed
        elif isinstance(parsed, dict):
            for k in ("relations", "event_relations", "data", "results"):
                if isinstance(parsed.get(k), list):
                    result = parsed[k]
                    break
        if result is None:
            # 最后兜底：尝试直接找 [
            try:
                start = content.index('[')
                end = content.rindex(']') + 1
                result = json.loads(content[start:end])
            except Exception:
                result = None
        if isinstance(result, list):
            for r in result:
                if isinstance(r, dict) and r.get("relation") in valid_relations:
                    relations.append({
                        "head": r.get("head", ""),
                        "tail": r.get("tail", ""),
                        "relation": r["relation"],
                        "head_type": r.get("head_type", ""),
                        "tail_type": r.get("tail_type", "")
                    })
        if not relations:
            print(f"ERI解析失败或无有效关系, 原始: {content[:300] if content else 'None'}")

    return relations


# ==================== 结构化分析生成 ====================

def generate_time_space_clustering(text, entities, events):
    locations = entities.get("LOC", [])
    time_entities = entities.get("TIME", [])
    cluster_data = []

    for evt in events:
        evt_type = evt.get("event_type", "未知")
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        args = evt.get("event_argument", {})
        related_loc = [loc for loc in locations if loc in text]
        subject = args.get("Subject", "") if isinstance(args, dict) else ""
        obj = args.get("Object", "") if isinstance(args, dict) else ""

        cluster_data.append({
            "event": trigger or evt_type,
            "event_type": evt_type,
            "locations": related_loc[:3] if related_loc else (locations[:2] if locations else []),
            "time_entities": time_entities[:3],
            "description": f"{subject} {obj}".strip() or trigger or evt_type
        })

    if not cluster_data:
        for loc in locations[:5]:
            cluster_data.append({
                "event": f"涉及{loc}", "event_type": "地点相关",
                "locations": [loc], "time_entities": time_entities[:2],
                "description": f"文本中提及地点{loc}"
            })
        for time_ent in time_entities[:5]:
            cluster_data.append({
                "event": f"{time_ent}时期", "event_type": "时间相关",
                "locations": locations[:2], "time_entities": [time_ent],
                "description": f"文本中提及时间{time_ent}"
            })

    event_types_set = set(cd["event_type"] for cd in cluster_data)
    return {
        "total_clusters": len(event_types_set),
        "clusters": cluster_data,
        "locations_mentioned": locations,
        "times_mentioned": time_entities
    }


def generate_person_profile(text, entities, relations):
    persons = entities.get("PER", [])
    locations = entities.get("LOC", [])
    officials = entities.get("OFI", [])
    person_profiles = []

    # 统计每个人物的互动频次
    interaction_count = {}
    for rel in relations:
        src, tgt = rel["source"], rel["target"]
        interaction_count[src] = interaction_count.get(src, 0) + 1
        interaction_count[tgt] = interaction_count.get(tgt, 0) + 1

    # 用大模型为每个人物生成丰富画像
    if persons:
        person_summaries = {}
        try:
            persons_str = "、".join(persons[:15])
            locs_str = "、".join(locations[:10]) if locations else "无"
            ofis_str = "、".join(officials[:10]) if officials else "无"
            rels_sample = []
            for r in relations[:30]:
                rels_sample.append(f"{r.get('source','?')}-[{r.get('relation','?')}]->{r.get('target','?')}")
            rels_str = "\n".join(rels_sample) if rels_sample else "无"
            prompt = f"""
请基于以下古籍文本和实体关系，为每个人物生成结构化画像。人物列表：{persons_str}
地点：{locs_str}
官职：{ofis_str}
关系数据：
{rels_str}

原文（节选）：
{text[:3000]}

请严格以JSON数组格式返回，数组每个元素对应一个人物，字段如下：
- "name": 人物姓名（必填，必须与输入的姓名完全一致）
- "identity": 身份概述（如：开国皇帝、军事将领、文人墨客等，必填）
- "era": 时代特征（所处朝代/时期/时代背景，必填）
- "native_place": 籍贯或活动的主要地点（尽量从文本推断，可填"待考"）
- "official_positions": 担任或关联的官职（数组）
- "personality": 性格特征概括（2-4个词或短语）
- "key_events": 重要事迹（数组，3-5条，每条不超过50字）
- "summary": 人物综合评价（50-150字）
只返回JSON数组，不要任何额外文字，不要markdown代码块。"""
            content = call_deepseek([
                {"role": "system", "content": "你是古籍研究专家，擅长从古籍文本中提取人物画像信息，输出严格的JSON格式。"},
                {"role": "user", "content": prompt}
            ], max_tokens=3500, temperature=0.2)
            # 提取JSON
            import re as _re
            match = _re.search(r"\[.*\]", content, _re.S)
            if match:
                import json as _json
                try:
                    arr = _json.loads(match.group())
                    if isinstance(arr, list):
                        for item in arr:
                            if isinstance(item, dict) and item.get("name"):
                                person_summaries[item["name"]] = item
                except Exception:
                    pass
        except Exception as e:
            print(f"[person_profile] AI enrich failed: {e}")

        for person in persons[:20]:
            person_relations = []
            related_entities = set()
            for rel in relations:
                if rel["source"] == person:
                    person_relations.append({
                        "target": rel["target"], "relation": rel["relation"], "direction": "outgoing"
                    })
                    related_entities.add(rel["target"])
                elif rel["target"] == person:
                    person_relations.append({
                        "source": rel["source"], "relation": rel["relation"], "direction": "incoming"
                    })
                    related_entities.add(rel["source"])

            enrich = person_summaries.get(person, {})
            person_profiles.append({
                "name": person,
                "relations_count": len(person_relations),
                "related_entities": list(related_entities)[:15],
                "relations": person_relations[:10],
                "mentioned_count": text.count(person),
                "interaction_count": interaction_count.get(person, 0),
                "identity": enrich.get("identity", "待考"),
                "era": enrich.get("era", "待考"),
                "native_place": enrich.get("native_place", "待考"),
                "official_positions": enrich.get("official_positions", []) or [],
                "personality": enrich.get("personality", []) or [],
                "key_events": enrich.get("key_events", []) or [],
                "summary": enrich.get("summary", "")
            })

    return {
        "total_persons": len(persons),
        "profiles": person_profiles,
        "all_entities": entities
    }


def generate_historical_event_portrait(text, events, event_relations):
    chains = []
    used_events = set()
    for rel in event_relations:
        if rel["relation"] == "因果":
            chain_key = f"{rel['head']}->{rel['tail']}"
            if chain_key not in used_events:
                chains.append({
                    "head": rel["head"], "tail": rel["tail"],
                    "relation": rel["relation"],
                    "head_type": rel["head_type"], "tail_type": rel["tail_type"]
                })
                used_events.add(chain_key)

    type_stats = {}
    for evt in events:
        evt_type = evt.get("event_type", "未知")
        type_stats[evt_type] = type_stats.get(evt_type, 0) + 1

    event_type_groups = {}
    for evt in events:
        evt_type = evt.get("event_type", "未知")
        if evt_type not in event_type_groups:
            event_type_groups[evt_type] = []
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        event_type_groups[evt_type].append(trigger or evt_type)

    # 用大模型补充事件群像的背景、角色定位、演变、影响分析
    enriched_groups = {}
    if event_type_groups:
        try:
            groups_json = {}
            for k, v in list(event_type_groups.items())[:8]:
                groups_json[k] = v[:8]
            import json as _j
            groups_str = _j.dumps(groups_json, ensure_ascii=False)
            chains_str = ""
            if chains:
                chains_str = "\n".join([f"{c['head']} →{c['relation']}→ {c['tail']}" for c in chains[:15]])
            prompt = f"""
请基于以下古籍原文和事件群数据，为每个事件类型生成详细的历史事件群像分析。

事件类型分组：{groups_str}

因果关系链：
{chains_str if chains_str else "无"}

原文（节选）：
{text[:3000]}

请严格以JSON对象格式返回，键名必须是上面的事件类型名称，每个键对应的值是一个对象，包含：
- "background": 该类事件发生的时代/社会背景（30-100字）
- "key_roles": 核心角色定位（数组，2-4项，每项是"角色：人物名/功能描述"）
- "evolution": 事件演变过程（80-200字）
- "impact": 历史影响/价值分析（50-150字）
- "representative_events": 代表性事件（数组，2-5项，简要描述）
只返回JSON对象，不要任何额外文字，不要markdown代码块。"""
            content = call_deepseek([
                {"role": "system", "content": "你是历史研究专家，擅长分析历史事件的背景、角色、演变与影响。"},
                {"role": "user", "content": prompt}
            ], max_tokens=3500, temperature=0.3)
            import re as _re
            match = _re.search(r"\{.*\}", content, _re.S)
            if match:
                try:
                    enriched_groups = _j.loads(match.group())
                    if not isinstance(enriched_groups, dict):
                        enriched_groups = {}
                except Exception:
                    enriched_groups = {}
        except Exception as e:
            print(f"[event_portrait] AI enrich failed: {e}")

    # 构造详细事件列表
    detailed_events = []
    for idx, evt in enumerate(events[:50]):
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        evt_type = evt.get("event_type", "未知")
        args = evt.get("event_argument", {})
        if not isinstance(args, dict):
            args = {}
        detailed_events.append({
            "index": idx + 1,
            "event_type": evt_type,
            "trigger": trigger or evt_type,
            "arguments": args,
            "summary": f"{args.get('Subject', '')} {trigger} {args.get('Object', '')}".strip() or trigger
        })

    return {
        "total_events": len(events),
        "event_types": type_stats,
        "event_type_groups": event_type_groups,
        "causal_chains": chains,
        "event_relations": event_relations,
        "events": events,
        "detailed_events": detailed_events,
        "enriched_analysis": enriched_groups
    }


def generate_story_expression(text, entities, relations, events, person_profile=None, event_portrait=None):
    # 构造图谱 nodes/edges（辅助可视化）
    nodes = []
    edges = []
    node_set = set()

    for person in entities.get("PER", []):
        if person not in node_set:
            nodes.append({"id": f"p_{person}", "name": person, "labels": ["Person"], "properties": {"type": "人物"}})
            node_set.add(person)

    for loc in entities.get("LOC", []):
        if loc not in node_set:
            nodes.append({"id": f"l_{loc}", "name": loc, "labels": ["Location"], "properties": {"type": "地点"}})
            node_set.add(loc)

    for ofi in entities.get("OFI", []):
        if ofi not in node_set:
            nodes.append({"id": f"o_{ofi}", "name": ofi, "labels": ["Official"], "properties": {"type": "官职"}})
            node_set.add(ofi)

    for evt in events:
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        if trigger and trigger not in node_set:
            nodes.append({"id": f"e_{trigger}", "name": trigger, "labels": ["Event"], "properties": {"type": evt.get("event_type", "事件")}})
            node_set.add(trigger)

    for rel in relations:
        edges.append({
            "source": rel["source"], "target": rel["target"],
            "relation_type": rel["relation"], "properties": {}
        })

    for evt in events:
        trigger = evt.get("event_trigger", "") or evt.get("trigger", "")
        if not trigger:
            continue
        args = evt.get("event_argument", {})
        if isinstance(args, dict):
            for role, value in args.items():
                if value and value in node_set:
                    edges.append({
                        "source": trigger, "target": value,
                        "relation_type": f"事件{role}", "properties": {}
                    })

    stats = {
        "Person": sum(1 for n in nodes if "Person" in n["labels"]),
        "Location": sum(1 for n in nodes if "Location" in n["labels"]),
        "Event": sum(1 for n in nodes if "Event" in n["labels"]),
        "Official": sum(1 for n in nodes if "Official" in n["labels"])
    }

    # 用大模型生成古籍故事化叙事文本
    story_narrative = ""
    story_title = ""
    story_chapters = []
    try:
        persons_str = "、".join(entities.get("PER", [])[:20])
        locs_str = "、".join(entities.get("LOC", [])[:15])
        evts_list = []
        for evt in events[:20]:
            trigger = evt.get("event_trigger", "") or evt.get("trigger", "") or evt.get("event_type", "")
            evts_list.append(f"- [{evt.get('event_type','事件')}] {trigger}")
        evts_str = "\n".join(evts_list) if evts_list else "无"
        rels_list = []
        for r in relations[:25]:
            rels_list.append(f"{r.get('source','?')}→{r.get('target','?')}（{r.get('relation','?')}）")
        rels_str = "\n".join(rels_list) if rels_list else "无"

        prompt = f"""
请将以下古籍内容改编成一段**现代白话文**的故事化叙事文本（约500-1000字），语言通俗流畅，读者无需古文基础也能读懂；按章节组织，让人物和事件串联成完整生动的故事。

【涉及人物】：{persons_str if persons_str else "无"}
【涉及地点】：{locs_str if locs_str else "无"}
【主要事件】：
{evts_str}
【人物关系】：
{rels_str}

【原文】：
{text[:3000]}

请严格以JSON对象格式返回，包含以下字段：
- "title": 故事标题（现代简洁风格，15字以内）
- "prologue": 开篇引子（50-100字，交代时代背景与故事缘起，白话文）
- "chapters": 章节数组，包含3-6个章节，每章为一个对象：
    - "chapter_title": 章节小标题（10字以内，白话文）
    - "content": 章节内容（80-200字，现代白话文叙事，通顺易懂，有画面感）
- "epilogue": 结语/尾评（50-120字，现代文点评与思考）
- "tags": 故事标签（数组，3-5个现代文关键词）
只返回JSON对象，不要任何额外文字，不要markdown代码块。"""
        content = call_deepseek([
            {"role": "system", "content": "你是一位讲故事高手，擅长将晦涩的古籍史料改编成现代人爱读的白话故事，语言生动流畅，通俗易懂，人物形象鲜明，情节有画面感。输出必须是纯JSON，不要任何解释或markdown。"},
            {"role": "user", "content": prompt}
        ], max_tokens=4500, temperature=0.7)
        story_obj = parse_json_response(content) if content else None
        if isinstance(story_obj, dict):
            # 兼容多种键名
            title_candidates = ("title", "story_title", "故事标题", "name")
            for k in title_candidates:
                if isinstance(story_obj.get(k), str) and story_obj[k].strip():
                    story_title = story_obj[k].strip()
                    break
            prologue = ""
            for k in ("prologue", "prelude", "引子", "前言"):
                if isinstance(story_obj.get(k), str) and story_obj[k].strip():
                    prologue = story_obj[k].strip()
                    break
            epilogue = ""
            for k in ("epilogue", "coda", "结语", "尾评", "尾声"):
                if isinstance(story_obj.get(k), str) and story_obj[k].strip():
                    epilogue = story_obj[k].strip()
                    break
            chapters_raw = None
            for k in ("chapters", "chapter_list", "story_chapters", "章节", "contents", "sections"):
                val = story_obj.get(k)
                if isinstance(val, list) and val:
                    chapters_raw = val
                    break
            if not chapters_raw and isinstance(story_obj.get("story"), dict):
                sub = story_obj["story"]
                story_title = sub.get("title") or story_title
                chapters_raw = sub.get("chapters") if isinstance(sub.get("chapters"), list) else None
                prologue = sub.get("prologue") or prologue
                epilogue = sub.get("epilogue") or epilogue
            if isinstance(chapters_raw, list):
                for ch in chapters_raw:
                    if not isinstance(ch, dict):
                        continue
                    ct = ""
                    for kk in ("chapter_title", "title", "name", "heading", "小标题", "标题"):
                        if isinstance(ch.get(kk), str) and ch[kk].strip():
                            ct = ch[kk].strip()
                            break
                    body = ""
                    for kk in ("content", "body", "text", "narrative", "内容", "正文"):
                        if isinstance(ch.get(kk), str) and ch[kk].strip():
                            body = ch[kk].strip()
                            break
                    if ct or body:
                        story_chapters.append({
                            "chapter_title": ct or f"第{len(story_chapters)+1}章",
                            "content": body
                        })
            # 组装完整叙事（引子+N章+结语）
            if not story_chapters and not prologue and not epilogue:
                full_narrative = ""
                for k in ("narrative", "story_text", "full_text", "content", "故事全文"):
                    if isinstance(story_obj.get(k), str) and story_obj[k].strip():
                        full_narrative = story_obj[k].strip()
                        break
                if full_narrative:
                    story_narrative = full_narrative
                story_title = story_title or "古籍白话故事"
            else:
                parts = []
                if prologue:
                    parts.append(f"【引子】\n{prologue}")
                for idx, ch in enumerate(story_chapters, 1):
                    parts.append(f"【第{idx}章 {ch['chapter_title']}】\n{ch['content']}")
                if epilogue:
                    parts.append(f"【结语】\n{epilogue}")
                story_narrative = "\n\n".join(parts)
    except Exception as e:
        print(f"[story_expression] AI enrich failed: {type(e).__name__}: {e}")

    # 兜底：AI失败时生成简单的概览文本
    if not story_narrative:
        simple_parts = [f"【故事概览】"]
        if persons_str:
            simple_parts.append(f"本篇主要讲述的人物包括：{persons_str}。")
        if locs_str:
            simple_parts.append(f"故事发生的主要地点有：{locs_str}。")
        if evts_list:
            simple_parts.append("\n【关键事件】")
            simple_parts.extend(evts_list)
        story_narrative = "\n".join(simple_parts)
        story_title = story_title or "古籍白话故事"

    return {
        "nodes": nodes,
        "edges": edges,
        "stats": stats,
        "story_title": story_title,
        "story_narrative": story_narrative,
        "story_chapters": story_chapters,
        "tags": []
    }


# ==================== 语料库管理 ====================

def load_corpus_texts():
    corpus = []
    if not os.path.exists(CORPUS_DIR):
        return corpus

    for date_dir in sorted(os.listdir(CORPUS_DIR)):
        date_path = os.path.join(CORPUS_DIR, date_dir)
        if not os.path.isdir(date_path) or date_dir == "cluster-storage":
            continue
        for fname in os.listdir(date_path):
            if fname.endswith(".txt") and not fname.startswith("CLUSTER"):
                try:
                    fpath = os.path.join(date_path, fname)
                    with open(fpath, "r", encoding="utf-8") as f:
                        content = f.read()
                    title = fname.replace(".txt", "").split("_")[0]
                    
                    if not content.strip():
                        json_fname = fname.replace(".txt", ".json")
                        json_path = os.path.join(date_path, json_fname)
                        if os.path.exists(json_path):
                            with open(json_path, "r", encoding="utf-8") as jf:
                                json_data = json.load(jf)
                            if isinstance(json_data, list):
                                content = "\n".join(
                                    item.get("content", "") for item in json_data
                                    if item.get("content", "").strip()
                                )
                    
                    corpus.append({
                        "title": title, "content": content,
                        "date": date_dir, "source": fpath,
                        "char_count": len(content)
                    })
                except Exception as e:
                    print(f"加载文件失败 {fname}: {e}")
    return corpus


# ==================== API 路由 ====================

@app.route("/api/ner/predict", methods=["POST"])
def ner_predict():
    """Step 1: 命名体识别 (DeepSeek AI)"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    t0 = time.time()
    entities = call_ner(text)
    elapsed = round(time.time() - t0, 2)

    entity_list = []
    type_stats = {}
    type_names = {"PER": "人物", "LOC": "地点", "OFI": "官职", "TIME": "时间"}
    
    for etype, values in entities.items():
        cn_type = type_names.get(etype, etype)
        if values:
            type_stats[cn_type] = len(values)
        for v in values:
            entity_list.append({
                "text": v if isinstance(v, str) else str(v),
                "type": etype,
                "type_name": cn_type
            })

    entity_count = sum(len(v) for v in entities.values()) if entities else 0
    return jsonify({
        "status": "success",
        "step": 1,
        "name": "命名体识别 (NER)",
        "detail": f"识别到 {entity_count} 个实体",
        "total_entities": entity_count,
        "entities": entity_list,
        "entity_types": type_stats,
        "ner_result": entities,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/rel/predict", methods=["POST"])
def rel_predict():
    """Step 2: 人物关系抽取 (DeepSeek AI)"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    entities = data.get("entities", {})
    
    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    t0 = time.time()
    # 如果没有传入 entities，先做 NER
    if not entities:
        entities = call_ner(text)
    relations = call_rel(text, entities)
    elapsed = round(time.time() - t0, 2)

    rel_stats = {}
    for rel in relations:
        rtype = rel.get("relation", "未知")
        rel_stats[rtype] = rel_stats.get(rtype, 0) + 1

    return jsonify({
        "status": "success",
        "step": 2,
        "name": "人物关系抽取 (REL)",
        "detail": f"发现 {len(relations)} 条关系",
        "total_relations": len(relations),
        "relations": relations,
        "relation_types": rel_stats,
        "entities": entities,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/exe/predict", methods=["POST"])
def exe_predict():
    """Step 3: 事件信息抽取 (DeepSeek AI)"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    t0 = time.time()
    events = call_exe(text)
    elapsed = round(time.time() - t0, 2)

    type_stats = {}
    for evt in events:
        etype = evt.get("event_type", "未知")
        type_stats[etype] = type_stats.get(etype, 0) + 1

    return jsonify({
        "status": "success",
        "step": 3,
        "name": "事件信息抽取 (EXE)",
        "detail": f"抽取到 {len(events)} 个事件",
        "total_events": len(events),
        "event_list": events,
        "event_types": type_stats,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/eri/predict", methods=["POST"])
def eri_predict():
    """Step 4: 事件关系识别 (DeepSeek AI)"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    events = data.get("events", [])
    
    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    t0 = time.time()
    # 如果没有传入 events，先做 EXE
    if not events:
        events = call_exe(text)
    event_relations = call_eri(text, events)
    elapsed = round(time.time() - t0, 2)

    rel_stats = {}
    for rel in event_relations:
        rtype = rel["relation"]
        rel_stats[rtype] = rel_stats.get(rtype, 0) + 1

    return jsonify({
        "status": "success",
        "step": 4,
        "name": "事件关系识别 (ERI)",
        "detail": f"识别到 {len(event_relations)} 条事件关系",
        "total_events": len(events),
        "total_relations": len(event_relations),
        "events": events,
        "relations": event_relations,
        "relation_types": rel_stats,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/generate-report", methods=["POST"])
def generate_report():
    """Step 5: 生成结构化分析报告"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    entities = data.get("entities", {})
    relations = data.get("relations", [])
    events = data.get("events", [])
    event_relations = data.get("event_relations", [])

    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    t0 = time.time()
    person_profile = generate_person_profile(text, entities, relations)
    event_portrait = generate_historical_event_portrait(text, events, event_relations)
    story_expression = generate_story_expression(text, entities, relations, events, person_profile, event_portrait)
    elapsed = round(time.time() - t0, 2)

    return jsonify({
        "status": "success",
        "step": 5,
        "name": "生成结构化分析",
        "detail": f"人物:{person_profile['total_persons']}个 | 事件:{event_portrait['total_events']}个 | 故事表达:已生成",
        "person_profile": person_profile,
        "historical_event_portrait": event_portrait,
        "story_expression": story_expression,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """统一分析接口（兼容旧版，一次性返回所有结果）"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    start_time = time.time()
    steps = []

    # Step 0: 预处理
    t0 = time.time()
    steps.append({
        "step": 0, "name": "文本预处理", "status": "completed",
        "detail": f"文本长度 {len(text)} 字符",
        "duration": f"{time.time()-t0:.1f}s"
    })

    # Step 1: NER
    print("[1/5] DeepSeek AI 命名体识别...")
    t0 = time.time()
    entities = call_ner(text)
    entity_count = sum(len(v) for v in entities.values()) if entities else 0
    steps.append({
        "step": 1, "name": "命名体识别 (NER)", "status": "completed",
        "detail": f"识别到 {entity_count} 个实体",
        "duration": f"{time.time()-t0:.1f}s",
        "result": entities
    })

    # Step 2: REL
    print("[2/5] DeepSeek AI 人物关系抽取...")
    t0 = time.time()
    relations = call_rel(text, entities)
    steps.append({
        "step": 2, "name": "人物关系抽取 (REL)", "status": "completed",
        "detail": f"发现 {len(relations)} 条关系",
        "duration": f"{time.time()-t0:.1f}s",
        "result": relations[:10]
    })

    # Step 3: EXE
    print("[3/5] DeepSeek AI 事件信息抽取...")
    t0 = time.time()
    events = call_exe(text)
    steps.append({
        "step": 3, "name": "事件信息抽取 (EXE)", "status": "completed",
        "detail": f"抽取到 {len(events)} 个事件",
        "duration": f"{time.time()-t0:.1f}s",
        "result": events[:10]
    })

    # Step 4: ERI
    print("[4/5] DeepSeek AI 事件关系识别...")
    t0 = time.time()
    event_relations = call_eri(text, events)
    steps.append({
        "step": 4, "name": "事件关系识别 (ERI)", "status": "completed",
        "detail": f"识别到 {len(event_relations)} 条事件关系",
        "duration": f"{time.time()-t0:.1f}s",
        "result": event_relations[:10]
    })

    # Step 5: 生成结构化分析
    print("[5/5] 生成结构化分析...")
    t0 = time.time()
    person_profile = generate_person_profile(text, entities, relations)
    event_portrait = generate_historical_event_portrait(text, events, event_relations)
    story_expression = generate_story_expression(text, entities, relations, events, person_profile, event_portrait)
    steps.append({
        "step": 5, "name": "生成结构化分析", "status": "completed",
        "detail": f"人物:{person_profile['total_persons']}个 | 事件:{event_portrait['total_events']}个 | 故事表达:已生成",
        "duration": f"{time.time()-t0:.1f}s"
    })

    total_time = time.time() - start_time

    result = {
        "status": "success",
        "text": text,
        "steps": steps,
        "pipeline_log": [f"{s['name']}: {s['detail']}" for s in steps],
        "processing_time": f"{total_time:.1f}s",
        "ner_result": entities,
        "rel_result": relations,
        "exe_result": events,
        "eri_result": event_relations,
        "person_profile": person_profile,
        "historical_event_portrait": event_portrait,
        "story_expression": story_expression
    }

    print(f"\n分析完成! 耗时 {total_time:.1f}s")
    return jsonify(result)


# ==================== Agent 智能分析 ====================

@app.route("/api/agent/analyze", methods=["POST"])
def agent_analyze():
    """Step 6: Agent大模型融合分析 - 基于NER/REL/EXE/ERI结果生成综合分析报告"""
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    entities = data.get("entities", {})
    relations = data.get("relations", [])
    events = data.get("events", [])
    event_relations = data.get("event_relations", [])

    if not text:
        return jsonify({"status": "error", "message": "文本不能为空"}), 400

    # 构建分析上下文
    persons = entities.get("PER", [])
    locations = entities.get("LOC", [])
    offices = entities.get("OFI", [])
    times = entities.get("TIME", [])

    rel_summary = []
    for r in relations[:20]:
        rel_summary.append(f"{r.get('source','')} --{r.get('relation','')}--> {r.get('target','')}")

    evt_summary = []
    for e in events[:15]:
        trigger = e.get("event_trigger", "") or e.get("trigger", "")
        etype = e.get("event_type", "")
        evt_summary.append(f"[{etype}] {trigger}")

    eri_summary = []
    for r in event_relations[:15]:
        eri_summary.append(f"{r.get('head','')} --{r.get('relation','')}--> {r.get('tail','')}")

    prompt = f"""你是一位古籍研究专家Agent。请基于以下古文文本及其AI分析结果，撰写一份综合性的智能分析报告。

【古文原文】
{text[:1500]}

【命名体识别结果】
- 人物: {', '.join(persons) if persons else '无'}
- 地点: {', '.join(locations) if locations else '无'}
- 官职: {', '.join(offices) if offices else '无'}
- 时间: {', '.join(times) if times else '无'}

【人物关系】
{chr(10).join(rel_summary) if rel_summary else '无'}

【事件列表】
{chr(10).join(evt_summary) if evt_summary else '无'}

【事件关系】
{chr(10).join(eri_summary) if eri_summary else '无'}

请从以下几个方面撰写分析报告（使用Markdown格式）：

## 一、文本概述
简要概括文本内容，一句话说明核心事件。

## 二、核心人物分析
分析主要人物的身份、地位、性格特点以及在文本中的作用。

## 三、关键事件梳理
梳理文本中的关键事件，按时间或逻辑顺序排列，说明事件之间的因果和顺承关系。

## 四、人物关系网络
总结人物之间的关系格局，如权力结构、家族关系、政治联盟等。

## 五、历史地理信息
分析文本涉及的地理位置及其历史意义。

## 六、总结与启示
总结文本的历史价值，提炼核心观点。

注意：
1. 报告要专业、深入，体现古籍研究的特点
2. 如果某方面信息不足，可以简要说明
3. 语言风格：半文半白，典雅庄重"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位古籍研究专家Agent，擅长撰写深度分析报告。请使用Markdown格式，语言风格半文半白、典雅庄重。"},
        {"role": "user", "content": prompt}
    ], max_tokens=3000, temperature=0.5)

    elapsed = round(time.time() - data.get("_start_time", time.time()), 2)

    if content:
        return jsonify({
            "status": "success",
            "step": 6,
            "name": "Agent大模型融合",
            "detail": f"生成综合分析报告（{len(content)}字）",
            "agent_analysis": content,
            "processing_time": f"{elapsed}s"
        })
    else:
        return jsonify({
            "status": "error",
            "step": 6,
            "name": "Agent大模型融合",
            "detail": "Agent分析生成失败",
            "agent_analysis": "抱歉，Agent分析报告生成失败，请稍后重试。"
        }), 500


@app.route("/api/agent/chat", methods=["POST"])
def agent_chat():
    """Agent 追问对话"""
    data = request.get_json() or {}
    message = data.get("message", "").strip()
    text = data.get("text", "").strip()
    entities = data.get("entities", {})
    relations = data.get("relations", [])
    events = data.get("events", [])
    event_relations = data.get("event_relations", [])

    if not message:
        return jsonify({"status": "error", "message": "问题不能为空"}), 400

    # 构建上下文
    context_parts = []
    if text:
        context_parts.append(f"【原文】{text[:1000]}")
    if entities:
        for etype, values in entities.items():
            if values:
                type_names = {"PER": "人物", "LOC": "地点", "OFI": "官职", "TIME": "时间"}
                context_parts.append(f"【{type_names.get(etype, etype)}】{', '.join(values[:10])}")
    if relations:
        rel_text = "; ".join([f"{r.get('source','')}与{r.get('target','')}:{r.get('relation','')}" for r in relations[:10]])
        context_parts.append(f"【人物关系】{rel_text}")
    if events:
        evt_text = "; ".join([f"{e.get('event_type','')}:{e.get('event_trigger','') or e.get('trigger','')}" for e in events[:10]])
        context_parts.append(f"【事件】{evt_text}")
    if event_relations:
        eri_text = "; ".join([f"{r.get('head','')}-{r.get('relation','')}->{r.get('tail','')}" for r in event_relations[:10]])
        context_parts.append(f"【事件关系】{eri_text}")

    context = "\n".join(context_parts)

    prompt = f"""你是一位古籍研究Agent，已经对以下古文进行了深度分析。请基于分析结果回答用户的问题。

{context}

【用户问题】
{message}

请用专业、准确的中文回答。如果问题涉及分析结果中不存在的信息，请如实说明。回答要简洁，不要冗长。"""

    content = call_deepseek([
        {"role": "system", "content": "你是一位古籍研究Agent，基于已有的分析结果回答问题。回答要专业、准确、简洁。"},
        {"role": "user", "content": prompt}
    ], max_tokens=1500, temperature=0.5)

    if content:
        return jsonify({
            "status": "success",
            "response": content
        })
    else:
        return jsonify({
            "status": "error",
            "response": "抱歉，Agent暂时无法回答你的问题，请稍后重试。"
        }), 500


# ==================== 语料库相关接口 ====================

@app.route("/api/corpus/list", methods=["GET"])
def corpus_list():
    corpus = load_corpus_texts()
    result = []
    for i, c in enumerate(corpus):
        result.append({
            "id": i + 1,
            "title": c["title"],
            "category": "古籍",
            "createTime": c["date"] + "T00:00:00",
            "sentenceCount": max(1, c["char_count"] // 20),
            "date": c["date"],
            "preview": c["content"][:100],
            "char_count": c["char_count"]
        })
    return jsonify({
        "status": "success",
        "total": len(result),
        "data": result
    })


@app.route("/api/corpus/detail", methods=["POST"])
def corpus_detail():
    data = request.get_json() or {}
    title = data.get("title", "")
    corpus = load_corpus_texts()
    for item in corpus:
        if item["title"] == title:
            return jsonify({"status": "success", "data": item})
    return jsonify({"status": "error", "message": "未找到该语料"}), 404


@app.route("/api/corpus/rel", methods=["POST"])
def corpus_rel():
    """批量人物关系抽取（兼容旧前端接口）"""
    data = request.get_json() or {}
    corpus_id = data.get("id")
    title = data.get("title", "")
    corpus = load_corpus_texts()
    selected = None
    # 优先使用ID匹配，其次使用title匹配
    if corpus_id:
        for idx, item in enumerate(corpus):
            if idx + 1 == corpus_id:
                selected = item
                break
    elif title:
        for item in corpus:
            if item["title"] == title:
                selected = item
                break
    if not selected:
        return jsonify({"status": "error", "message": "未找到该语料"}), 404

    text = selected["content"]
    max_len = int(data.get("max_length", 3000))
    if len(text) > max_len:
        text = text[:max_len]

    start_time = time.time()
    
    # 先做NER获取实体
    entities = call_ner(text)
    # 再做REL
    relations = call_rel(text, entities)
    
    elapsed = round(time.time() - start_time, 2)

    # 统计关系类型
    rel_stats = {}
    for rel in relations:
        rtype = rel.get("relation", "未知")
        rel_stats[rtype] = rel_stats.get(rtype, 0) + 1

    return jsonify({
        "status": "success",
        "title": title,
        "text": text,
        "total_relations": len(relations),
        "relations": relations,
        "relation_types": rel_stats,
        "entities": entities,
        "processing_time": f"{elapsed}s"
    })


@app.route("/api/corpus/analyze", methods=["POST"])
def corpus_analyze():
    """语料分析（兼容旧接口）"""
    data = request.get_json() or {}
    title = data.get("title", "")
    corpus = load_corpus_texts()
    selected = None
    for item in corpus:
        if item["title"] == title:
            selected = item
            break
    if not selected:
        return jsonify({"status": "error", "message": "未找到该语料"}), 404

    text = selected["content"]
    max_len = int(data.get("max_length", 3000))
    if len(text) > max_len:
        text = text[:max_len]

    with app.test_request_context('/api/analyze', method='POST',
                                  json={"text": text}):
        return analyze()


@app.route("/api/corpus/ner", methods=["POST"])
def corpus_ner():
    """语料 NER 分析 - 调用原有 NER 模型 (端口 5001)"""
    data = request.get_json() or {}
    title = data.get("title", "")
    max_len = int(data.get("max_length", 3000))

    corpus = load_corpus_texts()
    selected = None
    for item in corpus:
        if item["title"] == title:
            selected = item
            break
    if not selected:
        return jsonify({"status": "error", "message": "未找到该语料"}), 404

    text = selected["content"]
    if len(text) > max_len:
        text = text[:max_len]

    # 调用原有 NER 模型 (端口 5001)
    try:
        resp = requests.post(
            "http://localhost:5001/predict",
            json={"text": text},
            timeout=120
        )
        ner_data = resp.json()
        if ner_data.get("code") == 200:
            entities = ner_data["data"].get("entities", {})
            total = sum(len(v) for v in entities.values())
            return jsonify({
                "status": "success",
                "text": text,
                "ner_result": entities,
                "total_entities": total
            })
        else:
            return jsonify({"status": "error", "message": "NER 模型返回错误"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": f"NER 服务调用失败: {str(e)}"}), 500


@app.route("/api/corpus/exe", methods=["POST"])
def corpus_exe():
    """语料事件抽取 - 使用 DeepSeek AI"""
    data = request.get_json() or {}
    title = data.get("title", "")
    max_len = int(data.get("max_length", 3000))

    corpus = load_corpus_texts()
    selected = None
    for item in corpus:
        if item["title"] == title:
            selected = item
            break
    if not selected:
        return jsonify({"status": "error", "message": "未找到该语料"}), 404

    text = selected["content"]
    if len(text) > max_len:
        text = text[:max_len]

    t0 = time.time()
    events = call_exe(text)
    elapsed = round(time.time() - t0, 2)

    type_stats = {}
    for evt in events:
        etype = evt.get("event_type", "未知")
        type_stats[etype] = type_stats.get(etype, 0) + 1

    return jsonify({
        "status": "success",
        "text": text,
        "total_events": len(events),
        "event_list": events,
        "event_types": type_stats,
        "processing_time": f"{elapsed}s"
    })


# ==================== 健康检查 ====================

@app.route("/health", methods=["GET"])
def health():
    corpus_count = len(load_corpus_texts())
    return jsonify({
        "status": "ok",
        "engine": "DeepSeek AI",
        "model": AGENT_MODEL,
        "corpus_count": corpus_count,
        "deepseek_configured": bool(DEEPSEEK_API_KEY),
        "version": "4.0"
    })


@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "service": "古籍统一AI分析服务 v4.0 (DeepSeek AI)",
        "version": "4.0",
        "endpoints": {
            "ner_predict": "POST /api/ner/predict - Step1: 命名体识别",
            "rel_predict": "POST /api/rel/predict - Step2: 人物关系抽取",
            "exe_predict": "POST /api/exe/predict - Step3: 事件信息抽取",
            "eri_predict": "POST /api/eri/predict - Step4: 事件关系识别",
            "generate_report": "POST /api/generate-report - Step5: 生成结构化分析",
            "analyze": "POST /api/analyze - 一键分析(兼容旧版)",
            "corpus_list": "GET /api/corpus/list - 语料库列表",
            "corpus_detail": "POST /api/corpus/detail - 语料详情",
            "corpus_analyze": "POST /api/corpus/analyze - 语料分析",
            "health": "GET /health - 健康检查"
        }
    })


if __name__ == "__main__":
    print("=" * 60)
    print("古籍统一AI分析服务 v4.0 (DeepSeek AI)")
    print(f"模型: {AGENT_MODEL}")
    print(f"语料库: {CORPUS_DIR}")
    print(f"DeepSeek: {'已配置' if DEEPSEEK_API_KEY else '未配置'}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5010, debug=False, threaded=True)