import logging
import os
from itertools import combinations
logging.basicConfig(level=logging.ERROR)
from utils.doc_use_tuple import get_doc_use_tuple_from_Anonymous_company
import argparse
from yacs.config import CfgNode
import asyncio
import random
from more_itertools import chunked
from collections import defaultdict
from tqdm import tqdm

import json
from utils.new_data_loader import AbsDataloader
import math
from agents.data import Data
from utils.new_file_utils import load_jsonl, get_num_lines, check_file_and_mkdir_for_save, save_jsonl, DataItem_Anonymous_company
from utils.new_data_prompt import GPT3FewShotSamplingPrompt
from agents.recagent import Agent

class GPT3TextCLS(object):
    def __init__(self, config: CfgNode,log_interval: int = 50):
        self.config = config
        self.prompt = GPT3FewShotSamplingPrompt()
        self.dataloader = AbsDataloader()
        self.log_interval = log_interval
        os.environ["OPENAI_API_KEY"] = self.config["api_keys"][0]
        self.data = Data(self.config)
        self.model = Agent()

    def step1_prepare_input(self):
        save_data_path = os.path.join(self.config["save_log_dir"], "doc_data.jsonl")
        test_items = [DataItem_Anonymous_company(*item) for item in get_doc_use_tuple_from_Anonymous_company()]
        batch_size = int(self.config['num_agents'])
        demonstration_candidates = []
        with open(save_data_path, "w", encoding='utf-8') as writer_f:
            for data_item_batch in tqdm(
                    chunked(test_items, batch_size),
                    total=math.ceil(len(test_items) / batch_size),
                    desc="step-1"
            ):
                data_item_texts = [item.text for item in data_item_batch]
                input_text_with_prompt = self.prompt.get_model_input_batch(
                    data_item_texts,
                    data_item_batch,
                    demonstrations_candidates=demonstration_candidates,
                    teacher_model=self
                )
                for item, prompt in zip(data_item_batch, input_text_with_prompt):
                    data_item_obj = {
                        "prompt_text": prompt,
                        "gold_label": item.label,
                        "text": item.text,
                        "query_str": item.query_str,
                        "query_lebal": item.query_lebal,
                        "query_id": item.query_id,
                        "serp_id": item.serp_id,
                        "order": item.order,
                        "dwell_time": item.dwell_time,
                        "his": item.his,
                        "serp_dwell_time": item.serp_dwell_time,
                        "url": item.url,
                        "query_freq": item.query_freq,
                        "industry_category": item.industry_category,
                        "a_duration": item.a_duration,
                        "b_duration": item.b_duration,
                        "c_duration": item.c_duration,
                        "duration_all": item.duration_all,
                        "search_intent": item.search_intent,
                        "primary_category": item.primary_category,
                        "secondary_category": item.secondary_category,
                        "next_query": item.next_query,
                        'expo_num_qc': item.expo_num_qc,
                        'total_clicks_number': item.total_clicks_number,
                        'max_clicked_rank': item.max_clicked_rank,
                        "source": item.source,
                        "remark": item.remark,
                        "cuid": item.cuid,
                        "search_demand": item.search_demand
                    }
                    writer_f.write(f"{json.dumps(data_item_obj, ensure_ascii=False)}\n")

        return save_data_path
    def doc_to_query_jsonl(self,  step1_prompt_data_path: str):
        saved_result_path = os.path.join(self.config["save_log_dir"], "query_input.jsonl")
        check_file_and_mkdir_for_save(saved_result_path, file_suffix=".jsonl")
        data_item_lst = load_jsonl(step1_prompt_data_path)
        batches = defaultdict(list)
        for item in data_item_lst:
            batches[str(item['query_id'])].append(item)
        all_batch_prompt_text = []
        def get_frequency_description(query_tag):
            if query_tag == 'low_freq':
                return "该查询的搜索频率较低，"
            elif query_tag == 'high_freq':
                return "该查询的搜索频率较高，"
            else:
                return ""
        def format_document_Anonymous_company(items, query_text):
            query_str = items[0].get("query_str", "none")
            clicked_docs_info = []
            for item in items:
                clicked_docs_info.append({
                    "position": int(item.get("serp_id", "none")) + 1,
                    "text": item.get("text", "none"),
                    "dwell_time": round(float(item.get("dwell_time", 0)) / 1000, 1)
                })
            query_text += (f"\"以下的内容是查询的过程：用户提交查询<{query_str}>，在搜索引擎响应后，")
            for idx, doc_info in enumerate(clicked_docs_info):
                query_text += (
                    f"用户的第{idx + 1}次点击选择了第{doc_info['position']}个位置的搜索结果，"
                    f"这个搜索结果的标题和摘要是:<{doc_info['text']}>，"
                    f"用户阅读了{doc_info['dwell_time']}秒。"
                )
            query_text += "然后，用户结束了本次query。\""
            return query_text

        def query_level_feature(item):
            if item['search_demand'] == "satisfy_ala":
                search_demand = "极致满足卡片结果"
            elif item['search_demand'] == "otherala":
                search_demand = "卡片结果"
            elif item['search_demand'] == "normal":
                search_demand = "自然结果"
            else:
                search_demand = item['search_demand']
            frequency_description = get_frequency_description(item['query_freq'])
            query_lebal = int(item.get("query_lebal",0))
            query_lebal_dict = {
                0: "不满意",
                1: "不满意",
                2: "满意",
                3: "满意"
            }
            description = query_lebal_dict.get(query_lebal, "")
            session_end_text = "这是整个搜索会话的最后一个查询。"\
                    if str(item['next_query'])=="nan" else (f"这不是整个搜索会话的最后一个查询"
                                                            f"，搜索者接下来的一个查询是“{item['next_query']}”")
            ex_str = (f"{frequency_description}" + f"搜索引擎展示了{search_demand}。" +
                      f"该查询属于“{item['industry_category']}”行业分类。" +
                      f"此次查询的主要意图为“{item['search_intent']}”，"
                      f"行业属于“{item['primary_category']}”中的“{item['secondary_category']}”。"
                      + session_end_text
                      )
            query_text = (
                f"1）请你阅读这些上下文信息，并思考小明本次query的搜索上下文"
                f"（与上文查询之间的关系分为RBCVS，即细化Refinement、扩展Broadening、比较Comparative、验证Verification、转换Shift查询）、本次query的搜索难度高中低（HML）和本次query的搜索类型导航型信息型和事务型（NIT）。"
                f"以下提供了该查询的上下文信息：用户在本次query中提交查询<{item['query_str']}>。\n"
                f"用户在本次query中的总点击次数为{int(item['total_clicks_number'])}次。\n"
                f"用户在本次query中的最大浏览深度是 {int(item['expo_num_qc'])}位。\n"
                f"用户点击的最大位置为第{int(item['max_clicked_rank'])}位。\n"
                f"用户在本次query上的总停留时间为{round(item['duration_all'] , 1)}秒。\n"
                f"搜索者在SERP页面上停留了{item['a_duration']}秒。" +
                f"然后用户结束了本次query。\n"+ex_str +
                f"2）请带着你推断出的上下文因素，观看用户的本次query的搜索过程，"
                f"并推导本次query{description}的原因作为规则。请你制定包含文档质量引发的满意\不满意规则，"
                f"亦可以使用文档质量结合可以反映用户满意度的隐式反馈变量或者行为序列模式作为规则。"
            )
            return query_text

        for key_value, batch_data_item in tqdm(batches.items(), total=len(batches), desc="Processing Batches"):
            batch_prompt_text = [
                {"role": "system",
                 "content": "你的任务是根据用户的搜索过程和最终的满意度来推断出一个评分标准/规则。"
                            "接下来你会先了解一些上下文信息，然后观看用户和信息检索系统在一个query中的交互过程。"
                            }
            ]
            query_text= query_level_feature(batch_data_item[0])
            temp_doc_text = format_document_Anonymous_company(batch_data_item, query_text)
            query_text = temp_doc_text+(f"请思考并制定评估单次query搜索满意度的评分标准，而不涉及具体的分数加减细则。"
                                        f"请总结最重要的一条或者两条规则，最多不超过三条。最终你只需要以编号列表形式提供评分标准。"
                                        f"规则应以用户为中心，简洁且互不重叠。请严格按照格式输出："
                                        "<上下文因素>\n"
                                        "...\n"
                                        "</上下文因素>\n"
                                        "<规则>\n"
                                        "1. [项目1]\n"
                                        "2. [项目2]\n"
                                        "3. [项目3]\n"
                                        "...\n"
                                        "</规则>")
            batch_prompt_text.append({"role": "user", "content": query_text})
            query_item = {
                "prompt_text": batch_prompt_text,
                "query_str": batch_data_item[0]["query_str"],
                "query_lebal": batch_data_item[0]["query_lebal"],
                "query_id": batch_data_item[0]["query_id"]}
            all_batch_prompt_text.append(query_item)
        save_jsonl(saved_result_path, all_batch_prompt_text)
        return saved_result_path

    def run_query_pre_results(self, step1_prompt_data_path: str, config_resume: bool = False):
        saved_result_path = os.path.join(self.config["save_log_dir"], "query_output.jsonl")
        if os.path.exists(saved_result_path) and config_resume:
            resume = True
        else:
            resume = False
        resume_offset = 0 if not resume else get_num_lines(saved_result_path)
        check_file_and_mkdir_for_save(saved_result_path, resume=resume, file_suffix=".jsonl")
        data_item_lst = load_jsonl(step1_prompt_data_path, offset=resume_offset)
        writer_mode = "w" if not resume else "a"
        writer_f = open(saved_result_path, writer_mode, encoding='utf-8')
        num_workers = int(self.config['num_agents'])

        for idx, batch_data_item in tqdm(enumerate(chunked(data_item_lst, num_workers)),
                                         total=math.ceil(len(data_item_lst) / num_workers), desc="step-2"):
            batch_prompt_text= []
            for i, item in enumerate(batch_data_item):
                batch_prompt_text.append(item["prompt_text"])
            api_keys = list(self.config['api_keys'])
            num_agents = int(self.config['num_agents'])
            gpt_returned_results = asyncio.run(self.model.forward(self.config["model_name"], api_keys, num_agents,batch_prompt_text,))
            gpt_returned_text = gpt_returned_results
            gpt_returned_logprobs = len(gpt_returned_results) * [None]
            for data_item, returned_text, returned_logprobs, batch_prompt_text_inputgpt in zip(batch_data_item, gpt_returned_text,
                                                                   gpt_returned_logprobs,batch_prompt_text):
                save_result_item = {"gpt_returned_result": returned_text, "prompt_text": str(batch_prompt_text_inputgpt),
                                    "query_str": data_item["query_str"],
                                    "query_lebal": data_item["query_lebal"],  "query_id": data_item["query_id"]
                                    }
                writer_f.write(f"{json.dumps(save_result_item,ensure_ascii=False)}\n")
        writer_f.close()
        return saved_result_path

    def classify_string(self, s):
        first_category = ['R', 'B', 'C', 'V', 'S']
        second_category = ['低', '中', '高']
        third_category = ['N', 'I', 'T']
        first_key = ''
        second_key = ''
        third_key = ''
        for char in s:
            if char in first_category and char not in first_key:
                first_key += char
            if char in second_category and char not in second_key:
                second_key += char
            if char in third_category and char not in third_key:
                third_key += char
        first_key = first_key or ''.join(first_category)
        second_key = second_key or ''.join(second_category)
        third_key = third_key or ''.join(third_category)
        return first_key, second_key, third_key
    def process_file(self, input_file, output_folder):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines:
            try:
                data = json.loads(line.strip())
                if data.get('gpt_returned_result') is None:
                    continue
                gpt_result = data.get('gpt_returned_result', '')
                if gpt_result == '':
                    continue
                first_key, second_key, third_key = self.classify_string(gpt_result)
                if first_key and second_key and third_key:
                    data['first_key'] = first_key
                    data['second_key'] = second_key
                    data['third_key'] = third_key
                    file_name = f"{first_key}_{second_key}_{third_key}.jsonl"
                    file_path = os.path.join(output_folder, file_name)
                    with open(file_path, 'a', encoding='utf-8') as out_file:
                        out_file.write(json.dumps(data, ensure_ascii=False) + '\n')
            except json.JSONDecodeError:
                continue

    def jaccard_similarity(self, set1: set, set2: set) -> float:
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        return intersection / union if union > 0 else 0

    def get_similarity_matrix(self, data):
        label_sets = [set(row.replace('.jsonl', '').split('_')) for row in data]
        n = len(data)
        similarity_matrix = [[0] * n for _ in range(n)]
        for i, j in combinations(range(n), 2):
            sim = self.jaccard_similarity(label_sets[i], label_sets[j])
            similarity_matrix[i][j] = sim
            similarity_matrix[j][i] = sim
        return similarity_matrix

    def batch_size_nearest_neighbor_sort(self, data, batch_size=4):
        data_sorted_by_category_count = sorted(
            data,
            key=lambda x: len(x.replace('.jsonl', '').split('_')),
            reverse=True
        )

        similarity_matrix = self.get_similarity_matrix(data_sorted_by_category_count)
        n = len(data_sorted_by_category_count)
        sorted_indices = [0]
        unvisited = set(range(1, n))
        while unvisited:
            recent_indices = sorted_indices[-batch_size:]
            def avg_similarity(candidate_idx):
                return sum(
                    similarity_matrix[i][candidate_idx]
                    for i in recent_indices
                ) / len(recent_indices)
            next_idx = max(unvisited, key=avg_similarity)
            sorted_indices.append(next_idx)
            unvisited.remove(next_idx)
        return [data_sorted_by_category_count[i] for i in sorted_indices]

    def read_jsonl_files(self, folder_path):
        merged_data = []

        filenames = [
            filename for filename in os.listdir(folder_path)
            if filename.endswith('.jsonl')
        ]
        sorted_filenames = self.batch_size_nearest_neighbor_sort(filenames)

        for filename in sorted_filenames:
            file_path = os.path.join(folder_path, filename)
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    data = json.loads(line.strip())
                    merged_data.append(data)
        return merged_data


    def query_jsonal_doc(self, output_query_path, output_update_query_path):
        query_lst = self.read_jsonl_files(output_query_path)
        error_data_item_lst=query_lst
        update_data_item_lst = []
        num_workers = int(self.config['num_agents'])
        def chunk_list(input_list, chunk_size):
            return [input_list[i:i + chunk_size] for i in range(0, len(input_list), chunk_size)]
        chunked_error_data_item_lst = chunk_list(error_data_item_lst, 4)
        for idx, batch_data_item in tqdm(enumerate(chunked(chunked_error_data_item_lst, num_workers)),
                                         total=math.ceil(len(chunked_error_data_item_lst) / num_workers),
                                         desc="step-3"):
            restr1 = "我有这些具有相似上下文因素的规则，希望将它们进行统一和总结，合并成为简洁的规则。以下是现在的规则列表："
            restr2 = (
                "并且我希望你检查这些：\n"
                "逻辑一致性分析\n"
                "请判断该规则是否与其他的规则不矛盾。\n"
                "无偏见管理\n"
                "请判断该规则是否符合常识。\n"
                "泛化检查\n"
                "请考虑以下的规则，尝试判断该规则是否比其他的规则更具泛化性，或者是否无法从其他的规则中得出更普遍的规则。\n"
                "无关紧要性识别\n"
                "请考虑以下的规则，尝试判断其是否不平凡（不平凡意味着规则应为完整句子，且前后子句的信息不应具有相同的含义）。\n"
                "请你不要输出检查和思考的过程，只需要输出你最后的规则结果。输出时请严格按照格式： "
                "<上下文因素>\n"
                "...\n"
                "</上下文因素>\n"
                "<规则>\n"
                "1. [规则1]\n"
                "2. [规则2]\n"
                "3. [规则3]\n"
                "...\n"
                "</规则>")
            combined_results = [restr1 +' '.join(f'"{inner_item["gpt_returned_result"]}"' for inner_item in sublist) + restr2
                for sublist in batch_data_item]
            prompt_text = [[{"role": "user", "content": combined_results_item }] for combined_results_item in combined_results]
            api_keys = list(self.config['api_keys'])
            num_agents = int(self.config['num_agents'])
            gpt_returned_results2 = asyncio.run(self.model.forward(self.config["model_name"], api_keys, num_agents, prompt_text,))
            first_items = [sublist[0] for sublist in batch_data_item]
            for previous_item, gpt_returned_results2_str, combined_results_str in zip(first_items, gpt_returned_results2, combined_results):
                previous_item["gpt_returned_result"] = gpt_returned_results2_str
                previous_item.update(
                    {"prompt_text": combined_results_str})
                update_data_item_lst.append(previous_item)
        save_jsonl(output_update_query_path, update_data_item_lst)
        return

    def process_jsonl(self, input_file, output_rules_file, output_test_file, sample_size=500):
        with open(input_file, 'r', encoding='utf-8') as file:
            data = [json.loads(line) for line in file]
        grouped_data = defaultdict(list)
        for item in data:
            grouped_data[item['query_id']].append(item)
        all_query_ids = list(grouped_data.keys())
        random.shuffle(all_query_ids)
        selected_query_ids = set(all_query_ids[:sample_size])
        rules_data = [item for item in data if item['query_id'] in selected_query_ids]
        test_data = [item for item in data if item['query_id'] not in selected_query_ids]
        with open(output_rules_file, 'w', encoding='utf-8') as file:
            for item in rules_data:
                json.dump(item, file, ensure_ascii=False)
                file.write('\n')
        with open(output_test_file, 'w', encoding='utf-8') as file:
            for item in test_data:
                json.dump(item, file, ensure_ascii=False)
                file.write('\n')
    def split_jsonl_by_query_label(self, input_filename, sat_filename, dsat_filename):
        with open(input_filename, 'r', encoding='utf-8') as infile, \
                open(sat_filename, 'w', encoding='utf-8') as sat_file, \
                open(dsat_filename, 'w', encoding='utf-8') as dsat_file:

            for line in infile:
                data = json.loads(line)
                query_lebal = data.get('query_lebal')
                if query_lebal in {2, 3}:
                    sat_file.write(line)
                elif query_lebal in {0, 1}:
                    dsat_file.write(line)

def run():
    parser = argparse.ArgumentParser(description="")
    parser.add_argument("--seed", default=2333, type=int, help="random seed")
    parser.add_argument("--random", action="store_true", default=False)
    parser.add_argument("--config_path", default="../config/", type=str, help="path to the config file.")
    parser.add_argument("--test_file_name", default="test", type=str)
    parser.add_argument("--step_idx", default="0-1-2-3", type=str)
    parser.add_argument("--resume", default=False, action="store_true")
    parser.add_argument("--fix_uid", default=False, action="store_true")
    parser.add_argument("-c", "--config_file", type=str, default='config/config.yaml', help="Path to config file")
    args = parser.parse_args()

    step_idx_lst = [str(idx) for idx in args.step_idx.split("-")]
    config = CfgNode(new_allowed=True)
    config.merge_from_file(args.config_file)
    gpt3_for_text_cls_task = GPT3TextCLS(config=config)
    base_path = gpt3_for_text_cls_task.config.save_log_dir
    if "0" in step_idx_lst:
        gpt3_for_text_cls_task.step1_prepare_input()
        gpt3_for_text_cls_task.process_jsonl(os.path.join(base_path,'doc_data.jsonl'), os.path.join(base_path,'doc_rules.jsonl'), os.path.join(base_path,'doc_test_data.jsonl'))

    if  "1" in step_idx_lst:
        unjudge_doc_path =os.path.join(base_path, "doc_rules.jsonl")
        gpt3_for_text_cls_task.doc_to_query_jsonl(unjudge_doc_path)
    if "2" in step_idx_lst:
        step1_save_path= os.path.join(base_path, 'query_input.jsonl')
        gpt3_for_text_cls_task.run_query_pre_results(step1_save_path, True if args.resume else False)
        step1_save_path_sat = os.path.join(base_path, 'rules_sat.jsonl')
        step1_save_path_dsat = os.path.join(base_path, 'rules_dsat.jsonl')
        gpt3_for_text_cls_task.split_jsonl_by_query_label(os.path.join(base_path,'query_output.jsonl'), step1_save_path_sat,
                                                          step1_save_path_dsat)
    if "3" in step_idx_lst:
        os.makedirs(os.path.join(base_path, 'sat'), exist_ok=True)
        os.makedirs(os.path.join(base_path, 'dsat'), exist_ok=True)
        num_iterations = gpt3_for_text_cls_task.config.num_combine
        for i in range(1, num_iterations + 1):
            if i == 1:
                filename = os.path.join(base_path,'rules_sat.jsonl')
            else:
                filename = os.path.join(base_path,'sat/query_update_output'+str(i)+'.jsonl')
            gpt3_for_text_cls_task.process_file(filename, os.path.join(base_path, "sat/"+str(i)))
            output_update_query_path = os.path.join(base_path, f"sat/query_update_output"+str(i+1)+".jsonl")
            gpt3_for_text_cls_task.query_jsonal_doc(os.path.join(base_path, "sat/"+str(i)), output_update_query_path)
        for j in range(1, num_iterations + 1):
            if j == 1:
                filename = os.path.join(base_path,'rules_dsat.jsonl')
            else:
                filename = os.path.join(base_path,'dsat/query_update_output'+str(j)+'.jsonl')
            gpt3_for_text_cls_task.process_file(filename, os.path.join(base_path, "dsat/"+str(j)))
            output_update_query_path = os.path.join(base_path, f"dsat/query_update_output"+str(j+1)+".jsonl")
            gpt3_for_text_cls_task.query_jsonal_doc(os.path.join(base_path, "dsat/"+str(j)), output_update_query_path)
if __name__ == "__main__":
    run()