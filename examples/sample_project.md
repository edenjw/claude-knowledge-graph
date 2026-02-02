---
title: 에하드성경
tags:
  - bible
  - react-native
  - expo
  - supabase
summary: 성경 앱 + 콘텐츠 플랫폼. React Native(Expo) + Next.js + Tamagui + Supabase.
---

# 에하드성경 (Echad Bible App)

## Overview

이스라엘 히브리어 원문 기반 성경 앱. 토라 포션, 절기 캘린더, 사용자 메모 기능.

## Tech Stack

- React Native (Expo)
- Next.js (웹 버전)
- Tamagui (크로스 플랫폼 UI)
- Supabase (인증 + DB)
- MongoDB (성경 API)
- Zustand (상태관리)
- AWS ECS Fargate (성경 API 서버)

## Progress

### 2025.01.15 기술 스택 확정

Monorepo 구조로 결정. [[Tamagui]] 도입.
- apps/native (Expo)
- apps/web (Next.js)
- packages/ui (Tamagui 컴포넌트)

### 2024.12.01 MVP 기획

성경 역본 데이터 + 사용자 메모 기능 우선.
