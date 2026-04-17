import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import requests
from google import genai

# 1. 시각화 한글 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

class FriendlyFitnessCoach:
    def __init__(self, gemini_key, public_key):
        # 💡 사용자가 이해하기 쉬운 직관적인 이름으로 변경!
        self.labels = ['악력', '윗몸일으키기', '왕복달리기', '유연성', '제자리멀리뛰기']
        self.public_key = public_key
        self.client = genai.Client(api_key=gemini_key)
        
        # 모델 우선순위 (Fallback 로직)
        self.model_candidates = ['gemini-2.0-flash', 'gemini-1.5-flash']
        self.selected_model = None

    def get_realtime_benchmark(self, age, gender):
        """공공데이터 서버에서 실시간 평균값을 긁어옵니다."""
        url = "http://apis.data.go.kr/B551014/SRCH_FTNESS_DATA_V2/getFtnessDataList"
        params = {
            'serviceKey': self.public_key,
            'pageNo': '1',
            'numOfRows': '50',
            'type': 'json'
        }
        try:
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            items = data.get('body', {}).get('items', [])
            if items:
                df = pd.DataFrame(items)
                target_age = (age // 10) * 10
                filtered = df[(df['AGRDE_NM'].str.contains(f"{target_age}대")) & 
                              (df['SEXDSTN_FLAG_NM'] == gender.upper())]
                if not filtered.empty:
                    print("✅ 실시간 전국 평균 데이터와 연결되었습니다!")
                    return [
                        filtered['MESURE_IEM_001_VALUE'].astype(float).mean(), # 악력
                        filtered['MESURE_IEM_003_VALUE'].astype(float).mean(), # 윗몸
                        filtered['MESURE_IEM_005_VALUE'].astype(float).mean(), # 왕복달리기
                        filtered['MESURE_IEM_006_VALUE'].astype(float).mean(), # 유연성
                        filtered['MESURE_IEM_008_VALUE'].astype(float).mean()  # 멀리뛰기
                    ]
        except:
            pass
        # 데이터가 없을 시 표준 평균값 (20대 여성 기준 예시)
        return [28.5, 36.0, 45.0, 19.0, 162.0] if gender.upper() == 'F' else [45.0, 42.0, 54.0, 12.0, 210.0]

    def get_ai_report(self, scores, user_info):
        # 가장 점수가 낮은 항목 찾기
        weakest_label = min(scores, key=scores.get)
        
        prompt = f"""
        당신은 친절한 AI 개인 트레이너입니다. 한국어로 답변하세요.
        사용자: {user_info['name']} ({user_info['age']}세, {user_info['gender']})
        평균 대비 체력 점수: {scores} (100점=전국 평균)
        가장 보완이 필요한 운동: {weakest_label}

        [요청사항]
        1. "근력", "근지구력" 같은 어려운 용어 대신 "{weakest_label}" 같은 운동 이름을 직접 사용해서 설명해 주세요.
        2. {user_info['name']}님이 이 운동을 왜 해야 하는지 재미있게 설명해 주세요.
        3. 집에서 쉽게 할 수 있는 운동 3가지를 추천하고 일주일 계획표를 짜주세요.
        """
        for model_id in self.model_candidates:
            try:
                response = self.client.models.generate_content(model=model_id, contents=prompt)
                self.selected_model = model_id
                return response.text
            except: continue
        return "AI 보고서 생성 실패"

    def draw_chart(self, scores, name):
        values = list(scores.values()) + [list(scores.values())[0]]
        angles = np.linspace(0, 2*np.pi, len(self.labels), endpoint=False).tolist() + [0]
        
        fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
        ax.plot(angles, [100]*6, color='gray', linestyle='--', label='전국 평균')
        ax.fill(angles, values, color='skyblue', alpha=0.5)
        ax.plot(angles, values, color='skyblue', linewidth=3, marker='o', label=f'{name}님')
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(self.labels, size=12) # 그래프에도 '악력', '윗몸일으키기' 등이 표시됨
        ax.set_ylim(0, 130)
        plt.title(f"🏆 {name}님의 체력 성적표", size=18, pad=30)
        plt.legend(loc='upper right')
        plt.show()

# --- 메인 실행부 ---
GEMINI_KEY = "AI 코드키 입력"
PUBLIC_KEY = "운동 인증키 입력"

coach = FriendlyFitnessCoach(GEMINI_KEY, PUBLIC_KEY)

print("😊 운동이 즐거워지는 AI 체력 분석기")
name = input("이름: ")
age = int(input("나이: "))
gender = input("성별(M/F): ")

print("\n📍 측정 결과를 하나씩 알려주세요!")
v1 = float(input("- 손에 꽉 쥐는 힘(악력, kg): "))
v2 = float(input("- 윗몸일으키기 횟수(회): "))
v3 = float(input("- 왕복 오래달리기 횟수(회): "))
v4 = float(input("- 몸 굽히기(유연성, cm): "))
v5 = float(input("- 제자리 멀리뛰기 거리(cm): "))

# 실시간 분석 진행
benchmark = coach.get_realtime_benchmark(age, gender)
user_scores = {label: round((val/bench)*100, 1) for label, val, bench in zip(coach.labels, [v1,v2,v3,v4,v5], benchmark)}

print(f"\n🚀 {name}님만을 위한 맞춤 보고서를 작성 중입니다...")
report = coach.get_ai_report(user_scores, {"name":name, "age":age, "gender":gender})

print("\n" + "="*80 + "\n" + report + "\n" + "="*80)
coach.draw_chart(user_scores, name)