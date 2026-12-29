# 제1우주공항

![도는 링과 중앙 항만, 그 너머로 보이는 지구](docs/hero.jpg)

지구에 궤도 엘리베이터가 단 두 기뿐인 시대, 그중 하나의 꼭대기에 사람과 AI가 모든 역량을 쏟아 지은 우주공항입니다. 역 전체를 블렌더로 만들고, 그 안을 웹브라우저에서 1인칭으로 걸어 다닐 수 있게 했습니다.

## 1인칭으로 둘러보기

### [웹브라우저에서 바로 걷기](https://faintrain.github.io/orbital-elevator-spaceport/)

막 도착한 승강차에서 내려 일곱 곳을 돌아봅니다. 유리 캡슐을 타면 창밖 풍경을 보며 이동합니다. 들어갈 때 약 140MB를 내려받으며, 외장 그래픽카드가 있는 PC를 권합니다.

| 키 | 동작 |
|---|---|
| `W` `A` `S` `D`, 마우스 | 걷기, 둘러보기 |
| `Shift` | 달리기 |
| `E` | 캡슐 안에서 행선지 고르기 |
| `Space` | 캡슐 이동 건너뛰기 |
| `M` | 원하는 곳으로 바로 이동 |
| `N` | 소리 켜기, 끄기 |
| `F` | 전체 화면 |

| | |
|:---:|:---:|
| ![승강 터미널](docs/walk-terminal.jpg)<br>**승강 터미널** · 지상에서 35,786 km | ![온실 정원](docs/walk-garden.jpg)<br>**온실 정원** · 숲이 만드는 공기 |
| ![관제 갤러리](docs/walk-gallery.jpg)<br>**관제 갤러리** · 사람과 AI가 함께 보는 하늘 | ![AI 코어 전망대](docs/walk-core.jpg)<br>**AI 코어 전망대** · 역의 심장 |
| ![격납고 10](docs/walk-hangar.jpg)<br>**격납고 10** · 셔틀을 고치고 다시 띄우는 곳 | ![여객 부두 E](docs/walk-lounge.jpg)<br>**여객 부두 E** · 달과 화성으로 떠나는 탑승구 |
| ![링 도시 전망대](docs/walk-ring.jpg)<br>**링 도시 전망대** · 스스로 도는 도시, 중력 1g | ![유리 캡슐](docs/walk-pod.jpg)<br>**유리 캡슐** · 관제 갤러리로 들어가는 길 |

### 내려받아 실행하기

윈도우 PC에서 인터넷 연결 없이도 걸을 수 있습니다. 처음 한 번만 연결이 필요합니다.

1. [Node.js](https://nodejs.org) 22.12 이상을 설치합니다.
2. 이 저장소를 내려받아 압축을 풉니다.
3. `walk/start.bat`을 더블클릭합니다. 처음 한 번은 준비에 1~2분이 걸립니다.

## 이미지와 영상

블렌더로 그린 정지 이미지 10장과 [15초 영상](renders/OrbitalElevator_Flythrough.mp4?raw=true)입니다. 그림을 누르면 원본이 열리고, 영상은 내려받아 볼 수 있습니다.

<p>
<a href="renders/02_Poster.png"><img src="docs/render-02.jpg" width="32%" alt="세로 포스터"></a>
<a href="renders/03_ThroughTheRing.png"><img src="docs/render-03.jpg" width="32%" alt="링 너머의 지구"></a>
<a href="renders/04_Ascent.png"><img src="docs/render-04.jpg" width="32%" alt="승강축을 따라 올라가는 길"></a>
<a href="renders/05_Pier.png"><img src="docs/render-05.jpg" width="32%" alt="부두에 붙은 여객선과 화물선"></a>
<a href="renders/06_RingCity.png"><img src="docs/render-06.jpg" width="32%" alt="링 안쪽의 도시"></a>
<a href="renders/07_Core.png"><img src="docs/render-07.jpg" width="32%" alt="AI 코어와 고리 셋"></a>
<a href="renders/08_UnderTheRim.png"><img src="docs/render-08.jpg" width="32%" alt="링 아래에서 올려다본 역"></a>
<a href="renders/09_ControlGallery.png"><img src="docs/render-09.jpg" width="32%" alt="관제 갤러리에서 내다본 항만"></a>
<a href="renders/10_ShuttleGates.png"><img src="docs/render-10.jpg" width="32%" alt="셔틀 탑승구"></a>
</p>

첫 번째 장면의 원본은 [01_Hero.png](renders/01_Hero.png)입니다.

## 폴더 구성

| 위치 | 내용 |
|---|---|
| `OrbitalElevator_Spaceport.blend` | 역 전체 모델입니다. 블렌더 5.3에서 저장했고, `textures` 폴더와 나란히 두고 열어야 합니다. |
| `renders/` | 정지 이미지와 영상 |
| `walk/` | 1인칭 웹 앱. [three.js](https://threejs.org), [postprocessing](https://github.com/pmndrs/postprocessing), [N8AO](https://github.com/N8python/n8ao)로 만들었습니다. |
| `textures/` | 지구와 은하수 사진, 별 목록 |
| `tools/blender/` | 모델과 앱 데이터를 만든 파이썬 스크립트. 내보낸 데이터는 `walk/tools/pack.mjs`로 앱에 넣습니다. |

## 자료 출처

| 자료 | 출처 |
|---|---|
| 지구의 낮 | NASA Earth Observatory, [Blue Marble: Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography-bathymetry/) |
| 지구의 밤 | NASA Earth Observatory, [Black Marble 2016](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) |
| 구름 | NASA Earth Observatory, [The Blue Marble (2002)](https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/) |
| 은하수 | NASA's Scientific Visualization Studio, [Deep Star Maps 2020](https://science.nasa.gov/svs/deep-star-maps-2020/). Gaia DR2: ESA/Gaia/DPAC |
| 별 목록 | [HYG Database](https://codeberg.org/astronexus/hyg) v4.1, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

별 목록을 가공해 만든 `textures/stars_hyg.npy`와 `walk/public/data/stars.bin`, 블렌더 파일 속 별에도 같은 CC BY-SA 4.0 조건이 적용됩니다.
