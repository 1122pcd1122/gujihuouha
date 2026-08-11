import os
import sys
import torch
import datetime
from flask import Flask, request, jsonify
from torch.utils.data import DataLoader

# === 兼容性补丁：roformer 依赖的旧版 RobertaConfig._output_attentions ===
import transformers.models.roberta.configuration_roberta as _roberta_config
_roberta_config.RobertaConfig._output_attentions = False
_original_init = _roberta_config.RobertaConfig.__init__
def _patched_init(self, *args, **kwargs):
    _original_init(self, *args, **kwargs)
    if not hasattr(self, '_output_attentions'):
        self._output_attentions = False
_roberta_config.RobertaConfig.__init__ = _patched_init
# ========================================================

# 引入项目依赖
from data_preprocessing import RadicalProcessor, radical_word2vec_model_path, radical_dict_path, POSProcessor, \
    pos_word2vec_model_path, Dataset, device
from label_Reflection import get_lid, label2id, id2label

from model import GuWenBERTModel, GuWenBERTEmbedding, EncoderWithMHSA, RoFormerModule, RadicalCNNEncoder, \
    PosCNNEncoder

# 初始化 Flask 应用
app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False


# -------------------------------------------------------------------------
# 预测核心类
# -------------------------------------------------------------------------
class SingleSentencePredictor:
    def __init__(self, model_path, label2id, id2label, device):
        self.device = device
        self.label2id = label2id
        self.id2label = id2label

        print(f"正在加载模型: {model_path} ...")
        self.model = torch.load(model_path, map_location=device, weights_only=False)
        self.model.to(device)
        self.model.eval()

        print("正在初始化特征处理器...")
        self.radical_processor = RadicalProcessor(radical_word2vec_model_path, radical_dict_path)
        self.pos_processor = POSProcessor(pos_word2vec_model_path)
        print("模型服务初始化完成。")

    def predict(self, text):
        if not text:
            return [], {}, {}

        chars = list(text)
        dummy_labels = ['O'] * len(chars)
        raw_data = [[chars, dummy_labels]]

        trans_data = get_lid(raw_data, self.label2id)

        dataset = Dataset(trans_data, self.label2id, self.id2label, self.device,
                          radical_processor=self.radical_processor,
                          pos_processor=self.pos_processor)
        dataloader = DataLoader(dataset, batch_size=1, shuffle=False, collate_fn=dataset.collate_fn)

        pred_labels = []
        with torch.no_grad():
            for batch_samples in dataloader:
                batch_data, batch_token_starts, batch_tags, batch_radicals, batch_pos = batch_samples
                batch_masks = batch_data.gt(0)

                outputs = self.model((batch_data, batch_token_starts, batch_radicals, batch_pos),
                                     token_type_ids=None,
                                     attention_mask=batch_masks,
                                     labels=None)
                logits = outputs[0]

                seq_len = logits.shape[1]
                decode_mask = torch.ones((1, seq_len), dtype=torch.uint8).to(self.device) > 0

                batch_output = self.model.crf.decode(logits, mask=decode_mask)
                pred_labels = [self.id2label.get(idx) for idx in batch_output[0]]
                with open("ner_debug.log", "a", encoding="utf-8") as f:
                    f.write(f"[{datetime.datetime.now()}] text: {text}\n")
                    f.write(f"[{datetime.datetime.now()}] logits shape: {logits.shape}\n")
                    f.write(f"[{datetime.datetime.now()}] CRF decoded IDs: {list(batch_output[0])}\n")
                    f.write(f"[{datetime.datetime.now()}] Predicted labels: {pred_labels}\n")
                    f.write(f"[{datetime.datetime.now()}] Unique labels: {set(pred_labels)}\n")
                break

        entities = self.extract_entities(chars, pred_labels)
        with open("ner_debug.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] Extracted entities: {entities}\n")
            f.write("---\n")
        return chars, pred_labels, entities

    def extract_entities(self, chars, tags):
        entities = {}
        entity = ""
        label = ""

        for char, tag in zip(chars, tags):
            if tag.startswith("B-"):
                if entity:
                    if label not in entities: entities[label] = []
                    entities[label].append(entity)
                entity = char
                label = tag[2:]
            elif tag.startswith("I-") and label == tag[2:]:
                entity += char
            else:
                if entity:
                    if label not in entities: entities[label] = []
                    entities[label].append(entity)
                entity = ""
                label = ""
        if entity:
            if label not in entities: entities[label] = []
            entities[label].append(entity)

        return entities


# -------------------------------------------------------------------------
# 全局变量与初始化
# -------------------------------------------------------------------------
MODEL_PATH = "model_best/model.pt"
predictor = None


def load_predictor():
    global predictor
    if os.path.exists(MODEL_PATH):
        try:
            predictor = SingleSentencePredictor(MODEL_PATH, label2id, id2label, device)
            # 修补模型中所有 RobertaConfig 的 output_attentions 属性
            import transformers.models.roberta.configuration_roberta as _rc
            for module in predictor.model.modules():
                if hasattr(module, 'config') and isinstance(module.config, _rc.RobertaConfig):
                    cfg = module.config
                    if not hasattr(cfg, 'output_attentions'):
                        cfg.output_attentions = False
                    if not hasattr(cfg, '_output_attentions'):
                        cfg._output_attentions = cfg.output_attentions
        except Exception as e:
            print(f"模型加载失败: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"错误: 找不到模型文件 {MODEL_PATH}")


# -------------------------------------------------------------------------
# Flask 路由定义
# -------------------------------------------------------------------------
@app.route('/predict', methods=['POST'])
def predict_entity():
    global predictor
    if not predictor:
        return jsonify({"code": 500, "msg": "模型未加载，请检查服务器日志"}), 500

    try:
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({"code": 400, "msg": "请求参数错误，请提供 'text' 字段"}), 400

        text = data['text']
        chars, tags, entities = predictor.predict(text)

        result = {
            "code": 200,
            "msg": "success",
            "data": {
                "text": text,
                "entities": entities,
            }
        }
        return jsonify(result)

    except Exception as e:
        return jsonify({"code": 500, "msg": f"服务器内部错误: {str(e)}"}), 500


@app.route('/health', methods=['GET'])
def health_check():
    status = "running" if predictor else "model_not_loaded"
    return jsonify({"status": status})


# -------------------------------------------------------------------------
# 启动服务
# -------------------------------------------------------------------------
if __name__ == '__main__':
    load_predictor()
    print("正在启动 Flask 服务...")
    app.run(host='0.0.0.0', port=5001, debug=False)