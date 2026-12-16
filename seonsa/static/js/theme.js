"use strict";
// ── 그림 설정 (색·크기) ──────────────────────────────
// 화면 색과 크기는 여기서만 바꾸면 게임 전체에 반영된다.
// 메뉴·글자 색은 style.css 맨 위 :root 에 있다.

const THEME = {
  // 카툰 외곽선
  ink: "#2b1d14",
  inkSoft: "rgba(43,29,20,0.55)",
  outline: 0.075,          // 외곽선 굵기 (1m 크기에 대한 비율)
  shadow: "rgba(30,20,10,0.28)",

  // 땅 색 (서버 지형 순서: 물, 자갈, 숲, 바위, 풀밭, 절벽)
  ground: [
    [72, 150, 178],   // 물
    [214, 190, 138],  // 자갈 강변
    [86, 124, 58],    // 숲 바닥
    [160, 152, 134],  // 바위 땅
    [140, 182, 84],   // 풀밭
    [104, 80, 60],    // 절벽
  ],
  groundNoise: 16,         // 땅 얼룩 세기
  water: { deep: "#3f86a6", shore: "#9fd6dc", foam: "rgba(240,252,255,0.75)", ripple: "rgba(225,245,255,0.35)" },

  // 사람
  skin: ["#f2c49b", "#e6b083", "#d39a6c", "#f5d2b0"],
  hair: ["#2a1d14", "#3b2618", "#1d1712", "#5a3a22"],
  pants: "#3b3a4a",
  // 예전 직업별 겉모습 (서버가 보내는 옷 색으로 찾는다)
  jobs: {
    "회사원": { shirt: "#2d3a4f", trim: "#e9e4d8", acc: "tie", hair: "spiky", pants: "#26324a", shoes: "#5a3520" },
    "간호사": { shirt: "#7fb7c9", trim: "#ffffff", acc: "cap", hair: "ponytail", pants: "#6fa3b8", shoes: "#e8e4dc" },
    "요리사": { shirt: "#f1ece0", trim: "#d0c6b0", acc: "toque", hair: "short", beard: true, pants: "#3a3a48", shoes: "#5a3520" },
    "체육교사": { shirt: "#3f7a4a", trim: "#f4f0e6", acc: "stripes", hair: "sporty", band: "#3f9a52", pants: "#3f7a4a", shoes: "#e8e4dc" },
    "공대생": { shirt: "#7a5b8c", trim: "#b49ac4", acc: "glasses", hair: "curly", pants: "#6b6448", shoes: "#d8d4cc" },
  },
  personScale: 1.25,       // 사람 그림 크기 배율 (카툰처럼 조금 크게)
  personHeight: 1.9,       // 사람 키 (m, 배율 적용 전)
  viewMeters: 27,          // 화면 짧은 쪽에 보이는 거리 (m). 작을수록 크게 보인다
  viewMetersPhone: 19,     // 휴대폰 화면에서

  // 짐승
  tiger: { fur: "#e8862e", dark: "#b8601c", stripe: "#2b1d14", belly: "#fbecd2", eye: "#ffd84a" },
  deer: { fur: "#b07a44", dark: "#8a5a2e", spot: "#f1dfc0", antler: "#e6d2aa" },
  rabbit: { fur: "#c2a582", ear: "#f0c6b2", tail: "#fbf6ee" },

  // 식물과 돌
  leaf: ["#3f7d3a", "#4e9142", "#5fa64c"],
  leafLight: "#8fcb62",
  trunk: "#7a5232",
  berry: "#7b3fb0",
  dryGrass: "#e0bf63",
  stone: "#a9a39a",
  stoneTop: "#cdc8bf",
  flint: "#41526b",
  clay: "#9a6a44",

  // 불
  flame: ["#ff5a1a", "#ff9a2a", "#ffd65a", "#fff3c0"],
  fireLight: [255, 150, 50],

  // 밤
  night: [8, 12, 34],      // 어둠 색
  nightMax: 0.93,          // 가장 어두울 때 진하기
  duskTint: [255, 110, 50],

  // 열차 칸
  train: { body: "#c9ced3", roof: "#e3e7ea", side: "#9aa2a9", stripe: "#3cb44a", window: "#2f4552", glass: "#8fb9cc" },

  // 글자
  font: '"Gowun Dodum", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif',
  fontBold: '"Jua", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif',
};
