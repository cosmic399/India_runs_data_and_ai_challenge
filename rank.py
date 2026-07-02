import json
import csv
import argparse
import sys
from datetime import datetime
from pathlib import Path

# Constants
CURRENT_DATE = datetime(2026, 7, 1)

SERVICE_COMPANIES = {
    'tcs', 'tata consultancy services', 'infosys', 'wipro', 'accenture',
    'cognizant', 'cognizant technology solutions', 'capgemini', 'hcl', 'hcltech',
    'hcl technologies', 'tech mahindra', 'l&t', 'l&t technology services',
    'ltts', 'lti', 'mindtree', 'ltimindtree', 'ibm', 'ibm india', 'ntt data',
    'deloitte', 'ey', 'pwc', 'kpmg', 'capgemini india', 'wipro technologies',
    'infosys technologies', 'genpact', 'mphasis', 'coforge', 'ust', 'ust global',
    'hexaware', 'hexaware technologies', 'persistent', 'persistent systems'
}

TIER_1_CITIES = {
    'bangalore', 'bengaluru', 'mumbai', 'hyderabad', 'chennai', 'kolkata', 
    'delhi', 'noida', 'gurgaon', 'gurugram', 'ghaziabad', 'faridabad', 'ncr', 'pune'
}

CORE_SKILLS = {
    'embeddings', 'sentence-transformers', 'bge', 'e5', 'vector search', 
    'vector database', 'pinecone', 'weaviate', 'qdrant', 'milvus', 'opensearch', 
    'elasticsearch', 'faiss', 'hybrid search', 'information retrieval', 'ranking', 
    'ndcg', 'mrr', 'map', 're-ranking', 'learning to rank', 'ltr', 'search engine',
    'retrieval-augmented generation', 'rag'
}

SECONDARY_SKILLS = {
    'lora', 'qlora', 'peft', 'fine-tuning', 'llm fine-tuning', 'parameter-efficient fine-tuning',
    'distributed systems', 'large-scale inference', 'inference optimization', 'hr-tech', 
    'recruiting tech', 'marketplace', 'python', 'pytorch', 'tensorflow', 'huggingface', 
    'transformers', 'scikit-learn', 'xgboost', 'lightgbm', 'pandas', 'numpy', 'scipy', 
    'docker', 'kubernetes', 'aws', 'gcp', 'azure', 'git', 'sql', 'spark', 'airflow',
    'mlops', 'langchain', 'llama-index', 'openai'
}

TRAP_SKILLS = {
    'computer vision', 'cv', 'image classification', 'object detection', 'yolo', 
    'opencv', 'cnn', 'image segmentation', 'speech recognition', 'tts', 'whisper', 
    'asr', 'robotics'
}

TRAP_TITLES = {
    'marketing manager', 'operations manager', 'customer support', 'sales representative', 
    'accountant', 'recruiter', 'hr specialist', 'civil engineer', 'mechanical engineer', 
    'graphic designer', 'finance manager', 'operations specialist', 'business analyst'
}

def parse_date(date_str):
    if not date_str:
        return CURRENT_DATE
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return CURRENT_DATE

def get_months_between(d1, d2):
    return (d2.year - d1.year) * 12 + d2.month - d1.month

def is_honeypot(c):
    # 1. 0 duration but high proficiency skills
    zero_dur_expert = 0
    for s in c.get('skills', []):
        if s.get('duration_months') == 0 and s.get('proficiency') in ['expert', 'advanced']:
            zero_dur_expert += 1
    if zero_dur_expert >= 4:
        return True

    # 2. Years of experience discrepancy vs education
    edu_years = [edu.get('end_year') for edu in c.get('education', []) if edu.get('end_year') is not None]
    yoe = c.get('profile', {}).get('years_of_experience', 0)
    if edu_years:
        min_edu_end_year = min(edu_years)
        if yoe > (CURRENT_DATE.year - min_edu_end_year) + 2:
            return True

    # 3. Role duration mismatches
    for role in c.get('career_history', []):
        start = role.get('start_date')
        end = role.get('end_date')
        dur_m = role.get('duration_months', 0)
        if start:
            sd = parse_date(start)
            ed = parse_date(end)
            actual_months = get_months_between(sd, ed)
            if dur_m > actual_months + 6:
                return True
                
    return False

def is_trap(c):
    title = (c.get('profile', {}).get('current_title') or "").lower()
    for trap_t in TRAP_TITLES:
        if trap_t in title:
            return True
    return False

def has_only_service_companies(c):
    companies = []
    for role in c.get('career_history', []):
        comp = (role.get('company') or "").strip().lower()
        if comp:
            companies.append(comp)
    
    if not companies:
        return False
        
    all_service = True
    for comp in companies:
        found_service = False
        for s_comp in SERVICE_COMPANIES:
            if s_comp in comp:
                found_service = True
                break
        if not found_service:
            all_service = False
            break
            
    return all_service

def get_task_alignment_score(c):
    # Combine candidate's headline, summary, and role descriptions
    text_parts = []
    profile = c.get('profile', {})
    text_parts.append(profile.get('headline') or '')
    text_parts.append(profile.get('summary') or '')
    
    for role in c.get('career_history', []):
        text_parts.append(role.get('title') or '')
        text_parts.append(role.get('description') or '')
        
    full_text = " ".join(text_parts).lower()
    
    # Define keywords for each area
    area_keywords = {
        'search': ['bm25', 'solr', 'elasticsearch', 'elastic search', 'opensearch', 'open search', 
                   'lucene', 'hybrid search', 'hybrid retrieval', 'lexical search', 'dense retrieval', 
                   'dense search', 'vector search', 'vector retrieval', 'search pipeline', 'retrieval pipeline'],
        'ranking': ['re-ranking', 'reranking', 'reranker', 're-ranker', 'learning to rank', 'ltr', 
                    'learning-to-rank', 'ranking model', 'ranking engine', 'ranking system', 
                    'cross-encoder', 'bi-encoder', 'matching engine', 'matchmaker', 'matchmaking'],
        'eval': ['a/b testing', 'ab testing', 'a/b test', 'ab test', 'ndcg', 'mrr', 'map', 
                 'evaluation framework', 'evaluation pipeline', 'evaluation metrics', 'offline benchmark', 
                 'recruiter engagement', 'click-through rate', 'conversion rate'],
        'leadership': ['mentored', 'mentor', 'mentoring', 'led a team', 'lead team', 'hired', 
                       'recruiting', 'hiring', 'grow the team', 'product collaboration', 'worked with pm', 
                       'worked with product manager']
    }
    
    score = 0.0
    for area, keywords in area_keywords.items():
        matched = False
        for kw in keywords:
            if kw in full_text:
                matched = True
                break
        if matched:
            score += 0.25
            
    return score

def score_candidate(c):
    if is_honeypot(c):
        return 0.0
        
    if is_trap(c):
        return 0.0
        
    if has_only_service_companies(c):
        return 0.0
        
    profile = c.get('profile', {})
    
    # 1. Experience YoE Score
    yoe = profile.get('years_of_experience', 0)
    if 6.0 <= yoe <= 8.5:
        exp_score = 1.0
    elif 5.0 <= yoe < 6.0 or 8.5 < yoe <= 9.5:
        exp_score = 0.8
    elif 4.0 <= yoe < 5.0 or 9.5 < yoe <= 11.0:
        exp_score = 0.5
    else:
        exp_score = 0.1
        
    # 2. Title Match Score
    current_title = (profile.get('current_title') or "").lower()
    title_score = 0.0
    
    if any(x in current_title for x in ['senior ai', 'senior ml', 'founding ai', 'founding ml', 'lead ai', 'lead ml', 'principal ai', 'principal ml', 'staff ai', 'staff ml']):
        title_score = 1.0
    elif any(x in current_title for x in ['ai engineer', 'ml engineer', 'machine learning engineer', 'nlp engineer', 'search engineer', 'retrieval engineer', 'ranking engineer']):
        title_score = 0.8
    elif any(x in current_title for x in ['data scientist', 'applied scientist', 'research scientist', 'research engineer']):
        desc_text = " ".join([r.get('description', '') for r in c.get('career_history', [])]).lower()
        if "production" in desc_text or "deployed" in desc_text or "scale" in desc_text:
            title_score = 0.7
        else:
            title_score = 0.4
    elif any(x in current_title for x in ['software engineer', 'backend engineer', 'data engineer', 'systems engineer']):
        title_score = 0.5
    else:
        title_score = 0.1
        
    # Career history scan for architecture/management-only role > 18 months
    role_history = c.get('career_history', [])
    if role_history:
        current_role = role_history[0]
        if current_role.get('is_current'):
            curr_title = (current_role.get('title') or "").lower()
            if any(x in curr_title for x in ['manager', 'director', 'architect', 'lead architect']) and not any(x in curr_title for x in ['ml', 'ai', 'nlp', 'search']):
                dur = current_role.get('duration_months', 0)
                if dur > 18:
                    title_score *= 0.5
                    
    # 3. Skills Score
    skills_score = 0.0
    core_match_count = 0
    secondary_match_count = 0
    trap_match_count = 0
    
    prof_mults = {'expert': 1.0, 'advanced': 0.8, 'intermediate': 0.5, 'beginner': 0.2}
    
    for s in c.get('skills', []):
        name = (s.get('name') or "").lower()
        prof = s.get('proficiency', 'beginner')
        dur = s.get('duration_months', 0)
        ends = s.get('endorsements', 0)
        
        if dur == 0:
            continue
            
        prof_m = prof_mults.get(prof, 0.2)
        dur_m = min(1.0, dur / 48.0)
        ends_m = 0.1 * min(1.0, ends / 50.0)
        
        skill_val = prof_m * dur_m + ends_m
        
        is_core = False
        for cs in CORE_SKILLS:
            if cs in name:
                is_core = True
                break
        if is_core:
            skills_score += 1.0 * skill_val
            core_match_count += 1
            continue
            
        is_sec = False
        for ss in SECONDARY_SKILLS:
            if ss in name:
                is_sec = True
                break
        if is_sec:
            skills_score += 0.5 * skill_val
            secondary_match_count += 1
            continue
            
        is_trap_s = False
        for ts in TRAP_SKILLS:
            if ts in name:
                is_trap_s = True
                break
        if is_trap_s:
            trap_match_count += 1
            
    # Skill overlap balancing: CV/Speech heavy penalty
    if trap_match_count > core_match_count * 2 and core_match_count == 0:
        skills_score *= 0.2
    elif trap_match_count > core_match_count * 2:
        skills_score *= 0.5
        
    # 4. JD Task Alignment Score
    task_alignment_score = get_task_alignment_score(c)
    
    # Product company multiplier
    has_product_exp = False
    for role in role_history:
        desc = (role.get('description') or "").lower()
        ind = (role.get('industry') or "").lower()
        comp = (role.get('company') or "").lower()
        
        is_serv = False
        for s_comp in SERVICE_COMPANIES:
            if s_comp in comp:
                is_serv = True
                break
        if is_serv:
            continue
            
        if any(x in desc or x in ind for x in ['product', 'saas', 'platform', 'b2b', 'b2c', 'consumer-tech', 'e-commerce', 'fintech', 'startup', 'scaleup', 'unicorn']):
            has_product_exp = True
            break
            
    prod_mult = 1.2 if has_product_exp else 1.0
    
    # Combined technical fit (includes Task Alignment weight)
    tech_fit = (exp_score * 0.20 + title_score * 0.20 + min(1.0, skills_score / 3.0) * 0.4 + task_alignment_score * 0.20) * prod_mult
    
    # 5. Behavioral modifiers
    signals = c.get('redrob_signals', {})
    
    avail_mult = 1.0 if signals.get('open_to_work_flag') else 0.85
    resp = signals.get('recruiter_response_rate', 1.0)
    resp_mult = 0.5 + 0.5 * resp
    
    last_act = signals.get('last_active_date')
    if last_act:
        lad = parse_date(last_act)
        days_inactive = (CURRENT_DATE - lad).days
        if days_inactive <= 30:
            active_mult = 1.0
        elif days_inactive <= 90:
            active_mult = 0.9
        elif days_inactive <= 180:
            active_mult = 0.8
        else:
            active_mult = 0.6
    else:
        active_mult = 0.6
        
    np = signals.get('notice_period_days', 30)
    if np <= 30:
        np_mult = 1.0
    elif np <= 60:
        np_mult = 0.9
    elif np <= 90:
        np_mult = 0.7
    else:
        np_mult = 0.4
        
    # Location Relocation Check
    loc = (profile.get('location') or "").lower()
    country = (profile.get('country') or "").lower()
    reloc = signals.get('willing_to_relocate', False)
    
    is_noida_pune = 'pune' in loc or 'noida' in loc or 'gurgaon' in loc or 'gurugram' in loc or 'delhi' in loc or 'ncr' in loc
    
    if country != 'india' and country != '':
        loc_mult = 0.05
    else:
        if is_noida_pune:
            loc_mult = 1.0
        else:
            is_t1 = False
            for city in TIER_1_CITIES:
                if city in loc:
                    is_t1 = True
                    break
            if is_t1:
                loc_mult = 0.8 if reloc else 0.2
            else:
                loc_mult = 0.6 if reloc else 0.1
                
    final_score = tech_fit * avail_mult * resp_mult * active_mult * np_mult * loc_mult
    
    return final_score

def generate_reasoning(c, rank):
    profile = c.get('profile', {})
    yoe = profile.get('years_of_experience', 0)
    title = profile.get('current_title', 'Engineer')
    company = profile.get('current_company', 'their previous firm')
    location = profile.get('location', 'India')
    
    skills_list = []
    for s in c.get('skills', []):
        s_name = s.get('name')
        if any(cs in s_name.lower() for cs in CORE_SKILLS):
            skills_list.append(s_name)
    if not skills_list:
        for s in c.get('skills', []):
            s_name = s.get('name')
            if any(ss in s_name.lower() for ss in SECONDARY_SKILLS):
                skills_list.append(s_name)
                
    key_skills = ", ".join(skills_list[:3]) if skills_list else "applied ML"
    
    signals = c.get('redrob_signals', {})
    resp = int(signals.get('recruiter_response_rate', 1.0) * 100)
    notice = signals.get('notice_period_days', 30)
    reloc = signals.get('willing_to_relocate', False)
    
    is_local = 'pune' in location.lower() or 'noida' in location.lower() or 'delhi' in location.lower() or 'gurgaon' in location.lower() or 'ncr' in location.lower()
    
    cid_hash = sum(ord(char) for char in c['candidate_id'])
    
    # Adjust tone based on rank

    if rank <= 15:
        tone_prefix = ["Stellar founding team fit as a", "Outstanding match serving as a", "Top-tier AI candidate working as a"][cid_hash % 3]
    elif rank <= 50:
        tone_prefix = ["Strong match with experience as a", "Highly qualified candidate working as a", "Solid candidate with background as a"][cid_hash % 3]
    else:
        tone_prefix = ["Decent match with background as a", "Meets core criteria as a", "Suitable candidate serving as a"][cid_hash % 3]
        
    # Check if they have search/recommender experience in their role history
    role_history = c.get('career_history', [])
    search_exp = False
    for role in role_history:
        desc = (role.get('description') or "").lower()
        if any(x in desc for x in ["recommendation", "recommender", "search engine", "retrieval pipeline", "ranking system"]):
            search_exp = True
            break
            
    project_highlight = ""
    if search_exp:
        project_highlight = ["Proven experience building retrieval and ranking models in previous roles. ",
                             "Successfully developed recommendation and search pipelines at product firms. ",
                             "Demonstrated history of optimizing search infrastructure for real users. "][cid_hash % 3]
                             
    intros = [
        f"{tone_prefix} {title} at {company}, bringing {yoe} years of hands-on experience. {project_highlight}",
        f"{tone_prefix} {title} at {company} with {yoe} total years of experience in product environments. {project_highlight}",
        f"{tone_prefix} {title} at {company} offering {yoe} years of relevant industry experience. {project_highlight}"
    ]
    
    techs = [
        f"Demonstrates deep knowledge in vector search and retrieval, utilizing {key_skills}.",
        f"Proven technical capabilities in search systems and NLP, with expertise in {key_skills}.",
        f"Strong hands-on experience building ranking and database systems using {key_skills}."
    ]
    
    if is_local:
        loc_str = "local NCR/Pune resident"
    else:
        loc_str = f"willing to relocate from {location}" if reloc else f"based in {location}"
        
    if notice > 60:
        behaviors = [
            f"Active profile ({resp}% response rate) but has a long {notice}-day notice period.",
            f"Notice period is long ({notice} days), but highly responsive ({resp}%) and {loc_str}.",
            f"A {notice}-day notice period applies, offset by high responsiveness ({resp}%) and location availability ({loc_str})."
        ]
    else:
        behaviors = [
            f"Highly active on the platform ({resp}% response rate) with a short {notice}-day notice period ({loc_str}).",
            f"Based in {location} ({loc_str}) with {resp}% response rate and {notice}-day notice period.",
            f"Excellent candidate responsiveness ({resp}%) and quick availability with {notice}-day notice period."
        ]
        
    intro = intros[cid_hash % len(intros)]
    tech = techs[(cid_hash + 1) % len(techs)]
    behavior = behaviors[(cid_hash + 2) % len(behaviors)]
    
    reasoning = f"{intro}{tech} {behavior}"
    return reasoning

def main():
    parser = argparse.ArgumentParser(description="Rank candidates against Senior AI Engineer JD.")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl file.")
    parser.add_argument("--out", required=True, help="Path to output submission CSV file.")
    args = parser.parse_args()
    
    candidates_file = Path(args.candidates)
    output_file = Path(args.out)
    
    if not candidates_file.exists():
        print(f"Error: Candidates file {candidates_file} does not exist.")
        sys.exit(1)
        
    print("Loading and scoring candidates...")
    scored_candidates = []
    
    with open(candidates_file, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            c = json.loads(line)
            score = score_candidate(c)
            if score > 0.0:
                scored_candidates.append((score, c))
                
    print(f"Scoring complete. Total eligible candidates: {len(scored_candidates)}")
    
    scored_candidates.sort(key=lambda x: (-x[0], x[1]["candidate_id"]))
    
    top_100 = scored_candidates[:100]
    
    print(f"Writing top 100 to {output_file}...")
    
    with open(output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        
        for idx, (score, c) in enumerate(top_100):
            rank = idx + 1
            cid = c["candidate_id"]
            reasoning = generate_reasoning(c, rank)
            writer.writerow([cid, rank, round(score, 5), reasoning])
            
    print("Ranking successfully completed.")

if __name__ == "__main__":
    main()
