"""Korean (한국어) translation strings for QMaxent.

Keys   = English source strings (as used in the code).
Values = Korean translations shown to the user.

To add or update a translation, edit this file and reload QGIS.

Translation policy:
  * Tab labels, group titles, section headers, and ordinary UI prose
    are translated to natural Korean.
  * Standard Maxent / SDM technical terms (Maxent, Jackknife, AUC,
    cloglog, hinge knots, beta multiplier, K-Fold, LOO, Checkerboard,
    Geographic K-Fold, Buffered LOO, etc.) are kept in English. This
    matches Korean SDM literature where these terms are used verbatim,
    and avoids visual asymmetry across the UI.
"""

STRINGS: dict[str, str] = {
    "Advanced settings": "세부설정",
    "Input NoData value:": "입력 NoData 값:",
    "Inference patch size (pixels):": "추론 패치 크기 (픽셀):",
    "Inference overlap size (pixels):": "추론 중첩 크기 (픽셀):",
    "Overwrite existing output": "기존 출력 파일 덮어쓰기",
    "GPU runtime ready.": "GPU 실행 환경 준비 완료",
    "Install GPU (NVIDIA CUDA) from QMaxent Dependencies.": "QMaxent 의존성 창에서 GPU (NVIDIA CUDA)를 설치하세요.",
    "Input and output must differ.": "입력과 출력 파일은 서로 달라야 합니다.",
    "Remove the existing output layer from QGIS first.": "먼저 QGIS에서 기존 출력 레이어를 제거하세요.",
    "Download a private Python runtime for the selected device? Internet and several GB of free disk space are recommended. Your QGIS Python environment will not be modified.": "선택한 장치용 Python 환경을 별도로 설치할까요? 인터넷 연결과 수 GB 이상의 여유 공간이 필요합니다. QGIS Python 환경은 변경하지 않습니다.",
    "Install GeoAI": "GeoAI 설치",
    "GeoAI (optional)": "GeoAI (선택 설치)",
    "GeoAI is not installed.": "GeoAI가 설치되지 않았습니다.",
    "Install a separate Python runtime for OmniWaterMask and DeepForest. GeoAI is independent of the basic QMaxent dependencies.": "OmniWaterMask와 DeepForest용 Python 환경을 별도로 설치합니다. QMaxent 기본 의존성과는 독립적입니다.",
    "Run GeoAI": "GeoAI 실행",
    "CPU (Default)": "CPU(기본)",
    "Water Detection (OmniWaterMask)": "수역 탐지 (OmniWaterMask)",
    "Individual Tree Crown Detection (DeepForest)": "개별 수관 탐지 (DeepForest)",
    "Input GeoTIFF:": "입력 GeoTIFF:",
    "Band numbers:": "밴드 번호:",
    "Minimum confidence:": "최소 신뢰도:",
    "GeoAI ready (Windows x64 / CPU).": "GeoAI 설치 완료 (Windows 64비트 / CPU)",
    "GeoAI installation is currently available on Windows x64 only.": "현재 GeoAI 설치는 Windows 64비트만 지원합니다.",
    "GeoAI is not installed. Install it from QMaxent Dependencies.": "GeoAI가 설치되지 않았습니다. QMaxent 의존성 창에서 GeoAI를 설치하세요.",
    "GeoAI is being installed in QMaxent Dependencies.": "QMaxent 의존성 창에서 GeoAI를 설치하고 있습니다.",
    "RGB + NIR bands in that order; use a cloud/shadow-masked image. The model may fetch water reference data online.": "빨강·초록·파랑·근적외선 순서로 밴드를 지정하세요. 구름과 그림자를 제거한 영상을 사용하세요. 수역 참고 자료를 온라인에서 받을 수 있습니다.",
    "8-bit RGB orthophoto with a projected CRS and pixels no larger than 1 m. Output is detection boxes, not a forest-cover mask.": "투영 좌표계와 1 m 이하 해상도의 8비트 RGB 정사영상을 사용하세요. 결과는 수관 탐지 박스이며 산림 피복 마스크가 아닙니다.",
    "Download a private Python runtime and both CPU model packages? Internet and several GB of free disk space are recommended. Your QGIS Python environment will not be modified.": "전용 Python과 두 모델의 CPU 패키지를 받을까요? 인터넷과 수 GB의 여유 공간을 권장합니다. QGIS의 Python 환경은 변경하지 않습니다.",
    "① GEE-based": "① GEE 기반",
    "④ Satellite / Land-cover Derivatives": "④ 위성영상 및 토지피복 기반",
    "1. Spectral Indices from Satellite Image": "1. 위성영상 광학지수",
    "Select a multiband raster": "다중밴드 위성영상 선택",
    "Satellite:": "위성:",
    "Create selected spectral indices": "선택 광학지수 생성",
    "2. Proximity from Land-cover Map": "2. 토지피복지도 근접도",
    "Select a categorical land-cover raster": "범주형 토지피복 래스터 선택",
    "Raster band:": "래스터 밴드:",
    "Target class value:": "대상 클래스값:",
    "Create proximity raster": "근접도 래스터 생성",
    "3. Output Folder": "3. 출력 폴더",
    "Select multiband satellite raster": "다중밴드 위성영상 선택",
    "Land-cover proximity": "토지피복 근접도",
    "Invalid raster layer.": "올바르지 않은 래스터 레이어입니다.",
    "Spectral indices": "광학지수",
    "Select a valid multiband raster.": "올바른 다중밴드 래스터를 선택하세요.",
    "Select at least one index.": "지수를 하나 이상 선택하세요.",
    "The raster has {actual} band(s), but {required} are required for {platform}.": "래스터는 {actual}개 밴드이지만 {platform} 처리에는 {required}개가 필요합니다.",
    "Failed to create {name}.": "{name} 생성에 실패했습니다.",
    "Created {n} spectral index raster(s).": "광학지수 래스터 {n}개를 생성했습니다.",
    "Select a valid categorical land-cover raster.": "올바른 범주형 토지피복 래스터를 선택하세요.",
    "Use a projected land-cover raster so proximity is calculated in metres.": "거리를 미터로 계산하려면 투영좌표계 토지피복 래스터를 사용하세요.",
    "The proximity raster could not be loaded.": "근접도 래스터를 불러오지 못했습니다.",
    "Proximity raster created: {path}": "근접도 래스터 생성 완료: {path}",
    "Derivative creation failed: {error}": "파생변수 생성 실패: {error}",
    "③ Digital Topographic Map (1:5,000)-based": "③ 수치지형도(1:5,000) 기반",
    "Select vector layers from a digital topographic map, then choose the raster environmental variables to derive.": "수치지형도의 벡터 레이어를 선택한 다음 생성할 래스터 환경변수를 선택하세요.",
    "1. Topographic Map Source Layers": "1. 수치지형도 원본 레이어",
    "Digital topographic map (1:5,000):": "수치지형도(1:5,000):",
    "Select a DXF or SHP file": "DXF 또는 SHP 파일 선택",
    "DXF: features where Layer contains 711 are selected automatically. SHP: F711-named contour files are recognized automatically.": "DXF는 Layer에 711이 포함된 피처를 자동 선택하고, SHP는 F711 형식의 등고선 파일을 자동 인식합니다.",
    "Select digital topographic map (1:5,000)": "수치지형도(1:5,000) 선택",
    "Digital topographic maps (*.dxf *.shp);;DXF files (*.dxf);;Shapefiles (*.shp)": "수치지형도 (*.dxf *.shp);;DXF 파일 (*.dxf);;Shapefile (*.shp)",
    "The selected file does not exist.": "선택한 파일이 존재하지 않습니다.",
    "Select a DXF or SHP file.": "DXF 또는 SHP 파일을 선택하세요.",
    "Could not open the selected topographic map.": "선택한 수치지형도를 열 수 없습니다.",
    "No contour features matched Layer LIKE '%711%'.": "Layer LIKE '%711%' 조건에 맞는 등고선 피처가 없습니다.",
    "No Layer field was found and the SHP filename does not contain F711. Select the contour layer manually below.": "Layer 필드가 없고 SHP 파일명에도 F711이 없습니다. 아래에서 등고선 레이어를 직접 선택하세요.",
    "Loaded {n} contour feature(s) using Layer LIKE '%711%'.": "Layer LIKE '%711%' 조건으로 등고선 피처 {n}개를 불러왔습니다.",
    "Loaded F711 contour layer: {name} ({n} features)": "F711 등고선 레이어 불러옴: {name} ({n}개 피처)",
    "Contour lines:": "등고선:",
    "Elevation values:": "고도값 추출:",
    "Not detected.": "추출되지 않음",
    "3. DEM-derived Environmental Variables": "3. DEM 기반 파생변수",
    "Elevation (DEM) — always generated": "고도 (DEM) — 항상 생성",
    "Slope from DEM": "DEM 기반 경사도",
    "Aspect from DEM": "DEM 기반 향",
    "Topographic Wetness Index (TWI)": "지형습윤지수 (TWI)",
    "2. Output Grid": "2. 출력 격자",
    "Cell size (m):": "셀 크기 (m):",
    "Interpolation:": "보간 방법:",
    "TIN (recommended)": "TIN (권장)",
    "IDW": "IDW",
    "Extract topographic variables": "수치지형도 환경변수 추출",
    "Configure source layers and derivation fields.": "원본 레이어와 파생 속성 필드를 설정하세요.",
    "Select topographic output folder": "수치지형도 출력 폴더 선택",
    "SAGA TWI available: {algorithm}": "SAGA TWI 사용 가능: {algorithm}",
    "SAGA TWI provider was not detected. Install or enable the SAGA Processing provider before extracting TWI.": "SAGA TWI provider가 감지되지 않았습니다. TWI 추출 전에 SAGA Processing provider를 설치하거나 활성화하세요.",
    "Detected elevation field: {field} ({minimum:g}–{maximum:g})": "고도값 필드 추출 완료: {field} ({minimum:g}–{maximum:g})",
    "Detected geometry Z values ({minimum:g}–{maximum:g})": "도형 Z 고도값 추출 완료 ({minimum:g}–{maximum:g})",
    "Elevation values were not detected in numeric fields or geometry Z.": "숫자형 속성 필드와 도형 Z 좌표에서 고도값을 찾지 못했습니다.",
    "Topographic variables": "수치지형도 환경변수",
    "Select contours with detectable elevation values first.": "고도값이 확인된 등고선을 먼저 선택하세요.",
    "Select an output folder.": "출력 폴더를 선택하세요.",
    "Creating DEM from contours...": "등고선으로 DEM을 생성하는 중...",
    "TWI was selected, but no DEM-based SAGA TWI algorithm is available.": "TWI가 선택되었지만 DEM 기반 SAGA TWI 알고리즘을 사용할 수 없습니다.",
    "Created {n} topographic raster(s).": "수치지형도 래스터 {n}개를 생성했습니다.",
    "Topographic extraction failed: {error}": "수치지형도 추출 실패: {error}",
    "Species search": "종 검색",
    "Scientific or Korean name:": "학명 또는 국명 입력:",
    "Search GBIF": "GBIF 검색",
    "Select a species from the search results.": "검색 결과에서 종을 선택하세요.",
    "Download area and period": "다운로드 영역 및 기간",
    "Layer extent": "레이어 범위",
    "Current map extent": "현재 지도 범위",
    "Area source:": "영역 지정:",
    "Select an area and click Apply.": "영역을 선택한 뒤 적용을 누르세요.",
    "Start:": "시작일:",
    "End:": "종료일:",
    "Record type:": "기록 유형:",
    "Maximum records:": "최대 건수:",
    "Output file:": "출력 파일:",
    "Download GBIF occurrences": "GBIF 출현 데이터 다운로드",
    "Ready": "준비",
    "All record types": "모든 기록 유형",
    "Enter a scientific or Korean name.": "학명 또는 국명을 입력하세요.",
    "Select a valid area layer.": "올바른 영역 레이어를 선택하세요.",
    "The area has no valid CRS.": "영역의 좌표계를 확인하세요.",
    "Invalid area extent. Choose a smaller region.": "유효한 영역이 아닙니다. 더 작은 범위를 지정하세요.",
    "Applied area: {name} (extent, EPSG:4326)": "영역: {name} (범위, EPSG:4326)",
    "Output file must have a .gpkg extension.": "출력 파일의 확장자는 .gpkg여야 합니다.",
    "Replace the existing GeoPackage?": "기존 GeoPackage 파일을 교체하시겠습니까?",
    "Searching GBIF...": "GBIF 종 목록 검색 중...",
    "Downloading GBIF...": "GBIF 출현 데이터 다운로드 중...",
    "Found {n} taxa. Select the intended species or subspecies.": "{n}개 분류군 검색 완료. 원하는 종 또는 아종을 선택하세요.",
    "No taxa found. Korean names must be registered in GBIF; try a scientific name.": "검색 결과가 없습니다. 국명은 GBIF 등록명만 조회됩니다. 학명으로 검색해 보세요.",
    "No occurrences match the selected area, period and record type.": "선택한 영역·기간·기록 유형에 해당하는 출현자료가 없습니다.",
    "Saved {n} occurrences: {path}": "출현자료 {n}건 저장 완료: {path}",
    "Matching records: {total}; examined: {examined}; invalid coordinates: {skipped}.": "검색 일치: {total}건 / 조회: {examined}건 / 잘못된 좌표: {skipped}건",
    "The maximum record limit was reached; this is a partial result.": "최대 건수에 도달해 검색 결과 일부만 저장했습니다.",
    "② GBIF Download": "② GBIF 다운로드",
    "GeoAI result saved.": "GeoAI 결과를 저장했습니다.",
    "Output file already exists.": "출력 파일이 이미 존재합니다.",
    # Environmental Data / Earth Engine
    "Enter your Earth Engine-enabled Google Cloud project ID, not your email address.": "이메일 주소가 아니라 Earth Engine을 사용할 Google Cloud 프로젝트 ID를 입력하세요.",
    "Custom CRS": "사용자 지정 좌표계",
    "Select an area of interest first, then choose environmental variables to acquire from Google Earth Engine.": "먼저 관심지역을 선택한 다음 Google Earth Engine에서 내려받을 환경변수를 선택하세요.",
    "Google Earth Engine Connection": "Google Earth Engine 연결",
    "Cloud project ID:": "Cloud 프로젝트 ID:",
    "Connect Google account": "Google 계정으로 연결",
    "Not connected.": "연결되지 않음",
    "1. Area of Interest": "1. 관심지역 선택",
    "Region source:": "지역 선택 방식:",
    "Current map canvas extent": "현재 지도 화면 범위",
    "Polygon layer boundary": "폴리곤 레이어 경계",
    "Selected polygon features": "선택한 폴리곤 피처",
    "Polygon layer:": "폴리곤 레이어:",
    "2. Environmental Variables": "2. 환경변수 선택",
    "Terrain and Land Cover": "지형 및 토지피복",
    "Optical Indices": "광학지수",
    "WorldClim BIO Variables V1": "WorldClim BIO Variables V1",
    "WorldClim V1 BIO: 1960–1990 climate normals, native pixel size about 927.67 m. Downloads are fixed to 1,000 m resolution.": "WorldClim V1 BIO는 1960–1990 기후 평년값이며 원본 픽셀 크기는 약 927.67m입니다. 다운로드 해상도는 1,000m로 고정됩니다.",
    "3. Optical Index Period": "3. 광학지수 기간",
    "Start date:": "시작일:",
    "End date:": "종료일:",
    "Maximum cloud cover (%):": "최대 구름 비율 (%):",
    "Composite:": "합성 방법:",
    "Median (recommended)": "중앙값 (권장)",
    "Mean": "평균",
    "Maximum": "최댓값",
    "Minimum": "최솟값",
    "4. Output Settings": "4. 출력 설정",
    "Output folder:": "출력 폴더:",
    "Resolution (m):": "해상도 (m):",
    "Output CRS:": "출력 좌표계:",
    "Project CRS ({crs})": "프로젝트 좌표계 ({crs})",
    "Select CRS...": "좌표계 선택...",
    "Download selected environmental data": "선택한 환경데이터 다운로드",
    "Download one GeoTIFF per selected variable and add completed layers to QGIS and the Data tab.": "선택한 변수별 GeoTIFF를 내려받아 QGIS와 데이터 탭에 추가합니다.",
    "Stop download": "중단",
    "Connect Earth Engine to begin.": "먼저 Earth Engine에 연결하세요.",
    "Google Earth Engine": "Google Earth Engine",
    "Enter a Cloud project ID.": "Cloud 프로젝트 ID를 입력하세요.",
    "The Earth Engine API is not installed. Open QMaxent Dependencies and run Install / Update Dependencies.": "Earth Engine API가 설치되지 않았습니다. QMaxent 의존성 화면에서 의존성 설치/업데이트를 실행하세요.",
    "Starting authentication...": "인증을 시작하는 중...",
    "Earth Engine connected.": "Earth Engine 연결됨",
    "Reconnect": "다시 연결",
    "Select a region and variables to download.": "다운로드할 지역과 환경변수를 선택하세요.",
    "Connection failed: {error}": "연결 실패: {error}",
    "Select GEE output folder": "GEE 출력 폴더 선택",
    "Select a polygon layer.": "폴리곤 레이어를 선택하세요.",
    "The selected region contains no polygon geometry.": "선택한 지역에 폴리곤 도형이 없습니다.",
    "The selected region has no valid CRS.": "선택한 영역의 좌표계가 올바르지 않습니다.",
    "The selected region is empty.": "선택한 지역이 비어 있습니다.",
    "Connect Earth Engine first.": "먼저 Earth Engine에 연결하세요.",
    "Start date must not be after end date.": "시작일은 종료일보다 늦을 수 없습니다.",
    "Remove the existing output layers from QGIS or choose another folder.": "기존 결과 레이어를 QGIS에서 제거하거나 다른 출력 폴더를 선택하세요.",
    "Overwrite existing files?": "기존 파일을 덮어쓸까요?",
    "{n} output file(s) already exist and will be replaced.": "출력 파일 {n}개가 이미 있으며 새 파일로 교체됩니다.",
    "Stopping download...": "다운로드 중단 대기 중...",
    "Downloaded {n} GeoTIFF file(s); loaded {loaded} into QGIS.": "GeoTIFF {n}개를 내려받아 {loaded}개를 QGIS에 추가했습니다.",
    "Download cancelled.": "다운로드를 중단했습니다.",
    "Download failed: {error}": "다운로드 실패: {error}",
    "Current map extent: {width:.3f} × {height:.3f} map units": "현재 지도 범위: {width:.3f} × {height:.3f} 지도 단위",
    "The current map canvas extent will be used.": "현재 지도 화면 범위를 사용합니다.",
    "Selected features: {n}": "선택한 피처: {n}개",
    "Layer boundary: {name}": "레이어 경계: {name}",
    "Preparing {name}...": "{name} 준비 중…",
    "Downloading {name}...": "{name} 다운로드 중…",
    "Checking saved Earth Engine credentials...": "저장된 Earth Engine 인증 정보를 확인하는 중...",
    "Complete Google authorization in your web browser...": "웹브라우저에서 Google 인증을 완료하세요...",
    "Download complete.": "다운로드 완료.",
    "No ALOS DSM tiles intersect the selected region.": "선택 영역과 겹치는 ALOS DSM 타일이 없습니다.",
    "No Sentinel-2 images intersect the selected area from {start} to {end}.": "{start}부터 {end}까지 선택 영역과 겹치는 Sentinel-2 영상이 없습니다.",
    "No scenes met the cloud-cover limit; using all {n} scenes with pixel-level cloud masking.": "구름 비율 조건을 만족하는 영상이 없어 전체 영상 {n}개에 픽셀 단위 구름 마스크를 적용합니다.",
    "Environmental Data": "환경 데이터",

    # ── Plugin / dock titles ────────────────────────────────────────────────
    "QMaxent — Dependencies":               "QMaxent — 의존성",

    # ── Tab labels ──────────────────────────────────────────────────────────
    "① Data":                               "① 데이터",
    "② Parameters":                         "② 매개변수",
    "③ Training":                           "③ 훈련",
    "④ Results":                            "④ 결과",

    # ── Result sub-tabs ─────────────────────────────────────────────────────
    "Response Curves":                      "반응 곡선",
    "Jackknife Importance":                 "Jackknife 중요도",
    "Spatial Projection":                   "공간 예측",

    # ── Data tab ────────────────────────────────────────────────────────────
    "Presence Points Layer":                "출현 포인트 레이어",
    "Select a layer to see point count.":   "레이어를 선택하면 포인트 수가 표시됩니다.",
    "Environmental Rasters":                "환경변수 래스터 레이어",
    "Add from project":                     "프로젝트에서 추가",
    "Remove selected":                      "선택 제거",
    "Background Points":                    "배경점",
    "Sample count:":                        "샘플 수:",
    "No raster layers in project.":         "프로젝트에 래스터 레이어가 없습니다.",
    "No new raster layers to add.":         "새로 추가할 래스터 레이어가 없습니다.",
    "{n} presence points loaded":           "{n}개 포인트 로드됨",
    "Cannot read layer info.":              "레이어 정보를 읽을 수 없습니다.",

    # ── Parameters tab ──────────────────────────────────────────────────────
    "Feature Types":                        "피처 타입",
    "Auto (maxnet default rule by sample size)":  "자동 (출현점 수에 따른 maxnet 기본 규칙)",
    "Manual selection":                     "수동 선택",
    "Regularization":                       "정규화",
    "Regularization multiplier:":           "정규화 배율:",
    "Advanced":                             "고급 설정",
    "Hinge knots:":                         "Hinge knot 수:",
    "Threshold knots:":                     "Threshold knot 수:",
    "Add presences to background":          "출현점을 배경에 추가",
    "Add presences to the background sample so that the fitted "
    "density is consistent over the full study area "
    "(addsamplestobackground; Phillips et al. 2006, 2017).":
        "출현점을 배경 표본에도 포함하여 학습된 밀도가 전체 연구지역에 "
        "일관되도록 합니다 (addsamplestobackground; Phillips et al. 2006, 2017).",

    # Spatial evaluation group
    "Spatial evaluation":                   "공간 평가",
    "Method:":                              "방법:",
    "None (no cross-validation; training AUC only)":  "없음 (교차 검증 안 함, 훈련 AUC만 계산)",
    "Geographic K-Fold (Anderson 2023)":
        "Geographic K-Fold (Anderson 2023)",
    "Fix random seed:":                      "랜덤 시드 고정:",
    "On (default): use the seed value below for every "
    "stochastic operation (CV fold partitions, hold-out "
    "splits, priority-site shuffling, background draws). "
    "Same seed → identical results across runs.\n\n"
    "Off: a fresh random seed is drawn from the OS each "
    "run; results will vary slightly between runs. Useful "
    "when checking robustness to fold assignment without "
    "having to manually try multiple values.":
        "켬 (기본값): 아래 시드 값으로 모든 확률적 연산을 수행 (CV fold "
        "분할, hold-out 분할, 우선 조사대상지 셔플, background 추출). "
        "같은 시드 → 매 실행마다 동일한 결과.\n\n"
        "끔: 매 실행마다 OS에서 새로운 랜덤 시드를 가져와 결과가 약간씩 "
        "달라집니다. 여러 시드를 수동으로 시도하지 않고도 fold 분할에 "
        "대한 결과 robustness를 확인할 때 유용합니다.",
    "The seed value. The Overview sheet of results.xlsx "
    "records this value (or 'random (not fixed)' when the "
    "checkbox is off) so the run is fully reproducible.":
        "시드 값. results.xlsx의 Overview 시트에 이 값 (또는 체크박스가 "
        "꺼져 있으면 'random (not fixed)') 이 기록되어 실행을 완전히 "
        "재현할 수 있습니다.",
    "Random K-Fold (Phillips 2006)":
        "Random K-Fold (Phillips 2006)",
    "Geographic K-Fold (default) provides spatially-independent "
    "folds and is the recommended choice for unbiased "
    "generalization assessment when presence points show any "
    "spatial clustering (Roberts 2017).\n\n"
    "Random K-Fold is included for direct comparability with "
    "maxent.jar / ENMeval / dismo workflows; note it tends to "
    "inflate AUC estimates relative to spatial methods when "
    "presences are spatially autocorrelated.":
        "Geographic K-Fold (기본값)은 공간적으로 독립된 fold를 제공하며, "
        "출현점에 공간 군집이 존재할 때 일반화 성능을 편향 없이 "
        "평가할 수 있는 권장 방법입니다 (Roberts 2017).\n\n"
        "Random K-Fold는 maxent.jar / ENMeval / dismo 워크플로우와의 "
        "직접 비교를 위해 포함되었습니다. 출현점이 공간적으로 "
        "자기상관을 가질 때 공간 분할 방법보다 AUC 추정치가 "
        "부풀려지는 경향이 있습니다.",
    "Checkerboard (single spatial split; Muscarella 2014)":
        "Checkerboard (single spatial split; Muscarella 2014)",
    "Buffered LOO (Pearson 2007; Ploton 2020)":
        "Buffered LOO (Pearson 2007; Ploton 2020)",
    "Folds:":                               "Folds:",
    "Grid size (m):":                       "그리드 크기 (m):",
    "Buffer (m):":                          "버퍼 (m):",
    "Buffer distance in the CRS units of the presence layer "
    "(metres for projected CRSs; degrees for EPSG:4326). "
    "Choose a value appropriate to the species' dispersal range "
    "(Roberts et al. 2017; Ploton et al. 2020).":
        "출현 레이어 CRS 단위로 해석되는 버퍼 거리입니다 "
        "(투영 CRS는 m, EPSG:4326은 degree). 종의 분산 거리에 "
        "따라 적절히 설정하세요 (Roberts et al. 2017; Ploton et al. 2020).",
    "Each variable contributes 2*nknots-2 hinge features "
    "(maxnet default: 50).":
        "변수당 2*nknots-2 개의 hinge feature 가 생성됩니다 "
        "(maxnet 디폴트: 50).",
    "Each variable contributes 2*nknots-2 threshold features "
    "(maxnet default: 50).":
        "변수당 2*nknots-2 개의 threshold feature 가 생성됩니다 "
        "(maxnet 디폴트: 50).",

    "Jackknife variable importance":        "Jackknife 변수 중요도 분석",

    "Output Files":                         "출력 파일",
    "Model (.pkl):":                        "모델 파일 (.pkl):",
    "Results XLSX:":                        "결과 XLSX:",
    "Excel files (*.xlsx)":                 "Excel 파일 (*.xlsx)",
    "Enter path or click [...]":            "경로를 입력하거나 [...] 클릭",

    # ── Training tab ────────────────────────────────────────────────────────
    "Waiting...":                           "대기 중...",
    "Clear log":                            "로그 지우기",

    # ── Results tab — response curves ───────────────────────────────────────
    # Chart labels (axis titles, legend entries, plot titles) are kept
    # English in matplotlib by design — see the comment in
    # main_dock._show_response_curve. Only UI prose around the chart is
    # translated here.
    "Variable:":                            "변수:",
    "Response curve error: {e}":            "반응 곡선 오류: {e}",

    # ── Results tab — jackknife / variable importance ───────────────────────
    # Chart labels here are also kept English by design.
    "No jackknife or CV results.\nEnable them in Parameters and re-run.":
        "Jackknife 또는 CV 결과가 없습니다.\n매개변수 탭에서 활성화하고 다시 실행하세요.",
    "Chart error: {e}":                     "차트 오류: {e}",

    # ── Results tab — projection ─────────────────────────────────────────────
    "Applies the trained model to environmental rasters to produce a habitat suitability map.\n"
    "Uses the layers set in the ① Data tab.":
        "학습된 모델을 환경변수 래스터에 적용하여 서식지 적합도 지도를 생성합니다.\n"
        "래스터는 '① 데이터' 탭에서 설정한 레이어를 사용합니다.",
    "Output transform:":                    "출력 변환:",
    "Output raster:":                       "출력 래스터:",
    "Output path (.tif)":                   "저장 경로 (.tif)",
    "Auto-load result as QGIS layer":       "결과를 QGIS 레이어로 자동 로드",
    "▶  Run Spatial Projection":            "▶  공간 예측 실행",
    "Projecting...":                        "예측 진행 중...",
    "Projection complete.":                 "예측 완료.",
    "No model. Run Maxent first.":          "모델이 없습니다. 먼저 Maxent를 실행하세요.",
    "Enter output raster path.":            "출력 래스터 경로를 입력하세요.",
    "Set raster layers in ① Data tab.":     "① 데이터 탭에서 래스터 레이어를 설정하세요.",
    "Running projection...":                "공간 예측 중...",
    "Done: {path}":                         "완료: {path}",
    "Layer loaded: {name}":                 "레이어 로드: {name}",
    "Layer load error: {e}":                "레이어 로드 오류: {e}",

    # ── Bottom bar ──────────────────────────────────────────────────────────
    "Model not yet trained.":               "모델이 학습되지 않았습니다.",
    "▶  Run Maxent":                        "▶  Maxent 실행",
    "■  Stop":                              "■  중지",
    "Stopping...":                          "취소 중...",
    "Select a presence point layer.":       "출현 포인트 레이어를 선택하세요.",
    "Add environmental raster layers.":     "환경변수 래스터 레이어를 추가하세요.",
    "Data error: {e}":                      "데이터 오류: {e}",
    "All analysis complete.":               "모든 분석이 완료됐습니다.",
    "✓ All analysis complete.":             "✓ 모든 분석이 완료됐습니다.",

    # ── Setup dock ──────────────────────────────────────────────────────────
    "Environment Status":                   "환경 상태",
    "About":                                "안내",

    # About — three-block layout (plugin info, citation, dependencies)
    "<b>QMaxent</b> 0.1.0<br>"
    "Author: Byeong-Hyeok Yu &lt;bhyu@knps.or.kr&gt;<br>"
    "License: MIT — Copyright © 2026 Byeong-Hyeok Yu<br>"
    "Repository: "
    "<a href=\"https://github.com/osgeokr/qmaxent\">"
    "github.com/osgeokr/qmaxent</a>":
        "<b>QMaxent</b> 0.1.0<br>"
        "개발자: Byeong-Hyeok Yu &lt;bhyu@knps.or.kr&gt;<br>"
        "라이선스: MIT — Copyright © 2026 Byeong-Hyeok Yu<br>"
        "저장소: "
        "<a href=\"https://github.com/osgeokr/qmaxent\">"
        "github.com/osgeokr/qmaxent</a>",

    "<b>Dependencies:</b><br>"
    "QMaxent installs its dependencies into an isolated virtual "
    "environment so they do not affect QGIS.<br><br>"
    "One-time setup installs:<br>"
    "&nbsp;&nbsp;• elapid (Maxent engine)<br>"
    "&nbsp;&nbsp;• rasterio, geopandas (spatial I/O)<br>"
    "&nbsp;&nbsp;• scikit-learn, scipy, numpy<br>"
    "&nbsp;&nbsp;• matplotlib (result plots)<br><br>"
    "Approximate size: 300–500 MB":
        "<b>의존성:</b><br>"
        "QMaxent는 의존성 패키지를 격리된 가상 환경에 설치하여 "
        "QGIS 환경에 영향을 주지 않습니다.<br><br>"
        "최초 설치 항목:<br>"
        "&nbsp;&nbsp;• elapid (Maxent 엔진)<br>"
        "&nbsp;&nbsp;• rasterio, geopandas (공간 데이터 입출력)<br>"
        "&nbsp;&nbsp;• scikit-learn, scipy, numpy<br>"
        "&nbsp;&nbsp;• matplotlib (결과 시각화)<br><br>"
        "예상 용량: 300~500 MB",
    "Install location: ":                   "설치 위치: ",
    "Two or more raster layers have the same name: {names}":
        "이름이 같은 래스터 레이어가 둘 이상 있습니다: {names}",
    "The layer name is used as the variable name, so every "
    "raster needs its own. Rename one of them in the QGIS Layers "
    'panel (select it, press F2), then click "Add from project" again.':
        "레이어 이름이 변수 이름으로 쓰이므로 래스터마다 이름이 달라야 합니다. "
        "QGIS 레이어 패널에서 하나를 선택하고 F2로 이름을 바꾼 뒤 "
        "'프로젝트에서 추가'를 다시 눌러 주세요.",
    "<b>Dependencies:</b><br>"
    "QMaxent uses the Python packages that come with QGIS and "
    "installs only the missing ones into its own folder. "
    "The packages of QGIS are not changed.":
        "<b>의존성:</b><br>"
        "QMaxent는 QGIS에 포함된 파이썬 패키지를 그대로 사용하고, "
        "없는 패키지만 전용 폴더에 설치합니다. "
        "QGIS의 패키지는 변경하지 않습니다.",
    "Used from QGIS:":                      "QGIS 내장 패키지 사용:",
    "Installed by QMaxent (with a few small helper packages):":
        "QMaxent가 설치 (작은 보조 패키지 몇 개 포함):",
    "Approximate size: ~150 MB":            "디스크 용량: 약 150 MB",
    "Approximate size: ~350 MB":            "디스크 용량: 약 350 MB",
    "Old package folder":                   "이전 버전 패키지 폴더",
    "Remove old folder...":                 "이전 폴더 삭제...",
    "A package folder of QMaxent 0.2.0 or earlier is still on "
    "this computer (about 590 MB). This version does not use it:":
        "QMaxent 0.2.0 이하 버전의 패키지 폴더가 이 컴퓨터에 남아 있습니다 "
        "(약 590 MB). 현재 버전은 이 폴더를 사용하지 않습니다:",
    "Delete the old package folder?\n\n{folders}\n\n"
    "This version of QMaxent does not need it. If another QGIS "
    "profile on this computer still runs QMaxent 0.2.0 or earlier, "
    "that profile will have to install its dependencies again.":
        "이전 버전 패키지 폴더를 삭제할까요?\n\n{folders}\n\n"
        "현재 버전의 QMaxent에는 필요하지 않습니다. 이 컴퓨터의 다른 QGIS "
        "프로필에서 QMaxent 0.2.0 이하 버전을 아직 쓰고 있다면, 그 프로필은 "
        "의존성을 다시 설치해야 합니다.",
    "Could not delete:\n{folders}\n\n"
    "Files in it are still in use by this QGIS session. "
    "Restart QGIS and try again.":
        "삭제하지 못했습니다:\n{folders}\n\n"
        "폴더 안의 파일을 현재 QGIS 세션이 사용 중입니다. "
        "QGIS를 다시 시작한 뒤 시도해 주세요.",
    "Install / Update Dependencies":        "의존성 설치 / 업데이트",
    "Installed. Restart QGIS to finish.":   "설치했습니다. QGIS를 다시 시작하면 완료됩니다.",
    "Checking dependencies...":             "의존성 확인 중...",
    "Restart QGIS to finish the dependency update.":
        "QGIS를 다시 시작하면 의존성 업데이트가 완료됩니다.",
    "Packages from an earlier QMaxent installation are still "
    "loaded in this QGIS session ({detail}).\n\n"
    "Please restart QGIS. Nothing else needs to be installed.":
        "이전 QMaxent 설치본의 패키지가 현재 QGIS 세션에 아직 로드되어 "
        "있습니다 ({detail}).\n\n"
        "QGIS를 다시 시작해 주세요. 추가로 설치할 것은 없습니다.",
    "Dependencies are not installed.":      "의존성이 설치되지 않았습니다.",
    "QMaxent's dependencies are not installed yet.\n\n"
    'Open "QMaxent — Dependencies" and click '
    '"Install / Update Dependencies".':
        "QMaxent 의존성이 아직 설치되지 않았습니다.\n\n"
        "'QMaxent — 의존성' 패널에서 '의존성 설치 / 업데이트'를 눌러 주세요.",
    "A dependency does not load inside QGIS.":
        "QGIS 안에서 로드되지 않는 의존성이 있습니다.",
    "A package QMaxent needs does not load inside this QGIS:\n"
    "{detail}\n\n"
    'Open "QMaxent — Dependencies" and click '
    '"Install / Update Dependencies". If the message stays, '
    "restart QGIS and try again.":
        "QMaxent에 필요한 패키지가 이 QGIS 안에서 로드되지 않습니다:\n"
        "{detail}\n\n"
        "'QMaxent — 의존성' 패널에서 '의존성 설치 / 업데이트'를 눌러 주세요. "
        "같은 메시지가 계속되면 QGIS를 다시 시작한 뒤 시도해 주세요.",
    "Cancel":                               "취소",
    "Remove Environment":                   "환경 삭제",
    "Starting installation...":             "설치 시작 중...",
    "Cancelling...":                        "취소 중...",
    "Checking...":                          "확인 중...",
    "Remove the QMaxent virtual environment?\n"
    "You will need to reinstall dependencies before using QMaxent again.":
        "QMaxent 가상 환경을 삭제하시겠습니까?\n"
        "삭제 후 QMaxent를 사용하려면 의존성을 다시 설치해야 합니다.",

    # ── Categorical variable handling (Data tab) ───────────────────────────
    "[continuous]":                         "[연속형]",
    "[categorical]":                        "[범주형]",
    "Treated as a continuous numeric variable "
    "(e.g. temperature, precipitation, elevation).":
        "연속형 수치 변수로 처리됩니다 "
        "(예: 기온, 강수량, 고도).",
    "Treated as categorical: one-hot encoded inside the model "
    "(e.g. land cover, biome, soil type).":
        "범주형으로 처리됩니다: 모델 내부에서 one-hot 인코딩됩니다 "
        "(예: 토지피복, 생물군계, 토양유형).",

    # ── distance_weights (sample bias correction) ──────────────────────────
    "Down-weight spatially clustered points":
        "공간 밀집 출현점 가중치 감소",
    "Reduce the influence of spatially clustered presences to "
    "correct for sample selection bias (Phillips et al. 2009; "
    "elapid distance_weights). Recommended when occurrence data "
    "come from opportunistic sources (e.g. GBIF, citizen "
    "science). Not recommended for systematic surveys or when "
    "clustering reflects genuine habitat preference.":
        "공간상 밀집된 출현점의 영향을 줄여 "
        "표본 선택 편향을 보정합니다 (Phillips et al. 2009; "
        "elapid distance_weights). GBIF 등 기회주의적 출처의 "
        "데이터에 권장되며, 체계적 조사 데이터나 군집이 "
        "실제 서식지 선호를 반영하는 경우에는 권장되지 않습니다.",

    # ── Raster consistency check & harmonization (explicit workflow) ──────
    "Check Raster Consistency":
        "래스터 일관성 점검",
    "Inspect every raster's CRS, extent, and resolution. "
    "If any of them disagree, a 'Harmonize to Folder…' button "
    "will appear so you can write aligned copies to a folder "
    "of your choosing (Hijmans 2024; SDMSelect Prepare_r_multi).":
        "모든 래스터의 CRS, 범위, 해상도를 점검합니다. 불일치가 "
        "발견되면 'Harmonize to Folder…' 버튼이 나타나며, 사용자가 "
        "지정한 폴더에 정합된 사본을 저장할 수 있습니다 "
        "(Hijmans 2024; SDMSelect Prepare_r_multi).",
    "Harmonize to Folder...":
        "폴더에 정합...",
    "Harmonize Rasters":
        "래스터 정합",
    "Harmonizing rasters...":
        "래스터 정합 중...",
    "Select harmonized output folder":
        "정합 결과 폴더 선택",
    "Could not create output folder:\n{e}":
        "출력 폴더 생성 실패:\n{e}",
    "Harmonization failed:\n{msg}":
        "정합 실패:\n{msg}",
    "Harmonized {n} raster(s) to:\n{path}":
        "{n}개의 래스터를 다음 위치에 정합:\n{path}",
    "Replace the unaligned originals in this project with "
    "the harmonized versions?":
        "프로젝트의 정합되지 않은 원본을 정합된 버전으로 교체하시겠습니까?",
    "Replace":
        "교체",
    "Add as additional layers":
        "추가 레이어로 추가",
    "Status: harmonized files written to {path}; "
    "project not changed.":
        "상태: 정합된 파일이 {path}에 작성됨, 프로젝트는 변경되지 않음.",
    "Status: not checked yet.":
        "상태: 아직 점검되지 않음.",
    "Status: ⚠ Could not read rasters ({err}).":
        "상태: ⚠ 래스터를 읽을 수 없음 ({err}).",
    "Status: ✓ All {n} rasters share grid (CRS: {crs}, "
    "resolution: {res}).":
        "상태: ✓ {n}개의 래스터가 모두 동일 격자를 공유 "
        "(CRS: {crs}, 해상도: {res}).",
    "Status: ⚠ Grid mismatch — {dims} differ across "
    "rasters. Click \"Harmonize to Folder…\" to align.":
        "상태: ⚠ 격자 불일치 — 래스터 간 {dims} 차이. "
        "'폴더에 정합...' 클릭으로 정합하세요.",
    "Target grid: the first raster in the list ({name}; {crs}, "
    "resolution {res}). Use ▲ ▼ to put another raster first.":
        "기준 격자: 목록의 첫 번째 래스터 ({name}; {crs}, 해상도 {res}). "
        "다른 래스터를 기준으로 하려면 ▲ ▼ 로 맨 위에 올리세요.",
    "{name}: had no NoData value; {value} was assigned, so "
    "cells outside the raster are not read as 0.":
        "{name}: NoData 값이 없어 {value}을(를) 지정했습니다. "
        "래스터 범위 밖의 셀이 0으로 읽히지 않습니다.",
    "{name}: had no NoData value and uses the full range "
    "of its data type; written as float32 with NoData {value}.":
        "{name}: NoData 값이 없고 자료형의 전체 범위를 사용하고 있어 "
        "float32로 기록하고 NoData를 {value}(으)로 지정했습니다.",
    "CRS":          "CRS",
    "extent":       "범위",
    "resolution":   "해상도",
    "Environmental rasters do not share a common grid "
    "({mismatches} differ). Run \"Check Raster Consistency\" "
    "and \"Harmonize to Folder…\" in the ① Data tab to "
    "align them before training.":
        "환경 래스터가 공통 격자를 공유하지 않습니다 "
        "({mismatches} 불일치). 학습 전 ① Data 탭에서 "
        "'Check Raster Consistency'와 'Harmonize to Folder…'를 "
        "실행하여 정합하세요.",

    # ── Sample-size validation errors ──────────────────────────────────────
    "No valid presence points after removing rows with NoData "
    "in the environmental rasters. Check that your presence "
    "layer overlaps the raster extents and that the rasters "
    "have valid values at the presence locations.":
        "환경 래스터의 NoData 행을 제거한 후 유효한 출현점이 "
        "없습니다. 출현 레이어가 래스터 범위와 겹치는지, "
        "그리고 출현 위치에 유효한 래스터 값이 있는지 "
        "확인해 주세요.",
    "Too few presence points after removing NoData "
    "(n={n} < 5). Maxent is not reliable below 5 records; "
    "please collect more presences or expand the study area.":
        "NoData 제거 후 출현점이 부족합니다 (n={n} < 5). "
        "Maxent는 5개 미만의 기록에서는 신뢰하기 어렵습니다. "
        "더 많은 출현점을 수집하거나 연구 영역을 확장해 주세요.",
    "Too few background points after removing NoData "
    "(n={n} < 100). Increase the background sample count or "
    "check the raster coverage of the study area.":
        "NoData 제거 후 배경점이 부족합니다 (n={n} < 100). "
        "배경 샘플 수를 늘리거나 연구 영역의 래스터 커버리지를 "
        "확인해 주세요.",

    # ── Pickle security note (model load dialog) ──────────────────────────
    "⚠ Note: .pkl is a Python pickle file. Only load models from "
    "sources you trust (typically models you produced with this "
    "plugin); a malicious .pkl can execute arbitrary code on load.":
        "⚠ 참고: .pkl은 Python pickle 파일입니다. 신뢰할 수 있는 "
        "출처의 모델만 불러오세요 (일반적으로 본 플러그인으로 "
        "만든 모델). 악의적인 .pkl은 불러오는 시점에 임의 "
        "코드를 실행할 수 있습니다.",
    "Reduce the influence of spatially clustered presences to "
    "correct for sample selection bias (Phillips et al. 2009; "
    "elapid distance_weights). Recommended when occurrence data "
    "come from opportunistic sources (e.g. GBIF, citizen "
    "science). Not recommended for systematic surveys or when "
    "clustering reflects genuine habitat preference.":
        "공간상 밀집된 출현점의 영향을 줄여 "
        "표본 선택 편향을 보정합니다 (Phillips et al. 2009; "
        "elapid distance_weights). GBIF 등 기회주의적 출처의 "
        "데이터에 권장되며, 체계적 조사 데이터나 군집이 "
        "실제 서식지 선호를 반영하는 경우에는 권장되지 않습니다.",

    # ── Regularization tooltip ─────────────────────────────────────────────
    "Regularization multiplier (Phillips et al. 2017). "
    "Higher values produce smoother, more conservative response "
    "curves; lower values fit training data more tightly. "
    "Default 1.0 follows the maxent.jar / maxnet standard.":
        "정규화 배율 (Phillips et al. 2017). "
        "값이 클수록 더 매끄럽고 보수적인 반응 곡선이 생성되며, "
        "값이 작을수록 학습 데이터에 더 가깝게 적합됩니다. "
        "기본값 1.0은 maxent.jar / maxnet 표준을 따릅니다.",

    # ── Grid size tooltip ──────────────────────────────────────────────────
    "Checkerboard cell size in the CRS units of the presence "
    "layer (metres for projected CRSs; degrees for EPSG:4326). "
    "Choose a value matching the environmental autocorrelation "
    "length of the study area (Muscarella et al. 2014, ENMeval).":
        "체커보드 격자 크기 — 출현점 레이어 CRS 단위로 입력 "
        "(투영 좌표계는 미터; EPSG:4326은 도). "
        "연구 영역의 환경 자기상관 길이에 맞는 값을 선택하세요 "
        "(Muscarella et al. 2014, ENMeval).",

    # ── Example data dialog ────────────────────────────────────────────────
    "Download Example Dataset...":          "예제 데이터셋 다운로드...",
    "Download Example Dataset":             "예제 데이터셋 다운로드",
    "Downloads a small canonical SDM example dataset directly "
    "from its archival URL. After download, layers will be "
    "added to the current QGIS project automatically.":
        "표준 SDM 예제 데이터셋을 보관 URL에서 직접 다운로드합니다. "
        "다운로드 후 현재 QGIS 프로젝트에 레이어가 자동으로 추가됩니다.",
    "Dataset":                              "데이터셋",
    # Registry labels (passed through tr() in the dialog)
    "Bradypus variegatus (Phillips et al. 2006 standard)":
        "Bradypus variegatus (Phillips et al. 2006 표준)",
    "Brown-throated three-toed sloth occurrence + 8 bioclimatic "
    "rasters and 1 categorical biome raster covering South "
    "America. The canonical Maxent benchmark dataset, mirrored "
    "from the CRAN dismo R package.":
        "갈색목세발가락나무늘보 출현 + 남아메리카 영역의 8개 "
        "생물기후 래스터 및 1개 범주형 biome 래스터. CRAN dismo "
        "R 패키지에서 미러링한 Maxent 표준 검증 데이터.",
    "Ariolimax (banana slug, elapid default)":
        "Ariolimax (바나나민달팽이, elapid 기본 데이터)",
    "Banana slug occurrence + 6 cloud cover, leaf area index, "
    "and surface temperature rasters covering California. "
    "elapid's built-in example dataset.":
        "바나나민달팽이 출현 + 캘리포니아 영역의 운량·엽면적지수·"
        "지표온도 래스터 6개. elapid의 내장 예제 데이터.",
    "Save to:":                             "저장 위치:",
    "Select destination directory":         "저장 디렉토리 선택",
    "Please choose a destination directory.":
        "저장 디렉토리를 선택해 주세요.",
    "Please select a dataset.":
        "데이터셋을 선택해 주세요.",
    "Could not create destination directory:\n{e}":
        "저장 디렉토리를 만들 수 없습니다:\n{e}",
    "Starting download...":                 "다운로드 시작 중...",
    "Cancelling...":                        "취소 중...",
    "Download failed.":                     "다운로드 실패.",
    "Download failed:\n{msg}":              "다운로드 실패:\n{msg}",
    "Files were downloaded but could not be added "
    "to the project automatically:\n{e}":
        "다운로드는 완료되었지만 프로젝트에 자동으로 "
        "추가할 수 없습니다:\n{e}",
    "Example dataset '{ds}' is ready in:\n{path}\n\n"
    "Open the QMaxent Analysis dock to start training.":
        "예제 데이터셋 '{ds}' 준비 완료:\n{path}\n\n"
        "QMaxent 분석 도크를 열어 학습을 시작하세요.",
    "Example dataset '{ds}' is ready in:\n{path}\n\n"
    "Note: rasters were left in their original .grd "
    "format because rasterio is not available yet. "
    "Install plugin dependencies (Plugins → QMaxent → "
    "QMaxent Dependencies) and re-download to get "
    "GeoTIFF copies. The .grd files work fine for now.":
        "예제 데이터셋 '{ds}' 준비 완료:\n{path}\n\n"
        "참고: rasterio 가 설치되지 않아 래스터를 원본 .grd "
        "형식 그대로 유지했습니다. GeoTIFF 사본을 받으려면 "
        "플러그인 의존성을 먼저 설치한 뒤 (Plugins → QMaxent "
        "→ QMaxent Dependencies) 다시 다운로드 하세요. 지금 "
        "상태에서도 .grd 파일은 정상적으로 사용 가능합니다.",
    "Cancel":                               "취소",
    "Download":                             "다운로드",

    # ── Menu actions ────────────────────────────────────────────────────────
    "QMaxent Analysis":                     "QMaxent 분석",
    "QMaxent — Analysis":                   "QMaxent — 분석",
    "QMaxent Dependencies":                 "QMaxent 의존성",

    # ── File dialogs ────────────────────────────────────────────────────────
    "Select save location":                 "저장 위치 선택",
    "Pickle files (*.pkl)":                 "Pickle 파일 (*.pkl)",
    "GeoTIFF (*.tif)":                      "GeoTIFF (*.tif)",
    "Load QMaxent model":                   "QMaxent 모델 불러오기",

    # ── Model load flow ─────────────────────────────────────────────────────
    "Already trained a model?":             "이미 학습한 모델이 있습니까?",
    "Load existing model (.pkl)...":        "기존 모델 불러오기 (.pkl)...",
    "Load a previously saved QMaxent model and project it to "
    "rasters in the current QGIS project. You will be asked to "
    "match the model's variables to your raster layers.":
        "이전에 저장한 QMaxent 모델을 불러와 현재 QGIS 프로젝트의 "
        "래스터에 투영합니다. 모델의 변수와 래스터 레이어를 매칭하는 "
        "단계가 진행됩니다.",
    "Map model variables to rasters":       "모델 변수를 래스터에 매칭",
    "This model was trained on {n} variables in a specific order. "
    "Map each model variable to a QGIS raster layer below. "
    "Order matters: predictions are computed by raster position, "
    "not by name.":
        "이 모델은 {n}개의 변수를 특정 순서로 학습했습니다. "
        "아래에서 각 모델 변수에 QGIS 래스터 레이어를 매칭하세요. "
        "예측은 이름이 아닌 래스터의 *순서*로 계산되므로 순서가 중요합니다.",
    "⚠ No raster layers in the QGIS project. Add the required "
    "rasters to the project first, then load the model again.":
        "⚠ QGIS 프로젝트에 래스터 레이어가 없습니다. 필요한 래스터를 "
        "먼저 프로젝트에 추가한 뒤 모델을 다시 불러오세요.",
    "Model variable:":                      "모델 변수:",
    "QGIS raster layer:":                   "QGIS 래스터 레이어:",
    "— Select layer —":                     "— 레이어 선택 —",
    "Load model":                           "모델 불러오기",
    "⚠ The same raster is assigned to two or more variables. "
    "Each model variable needs its own raster.":
        "⚠ 같은 래스터가 둘 이상의 변수에 매칭되어 있습니다. "
        "각 모델 변수에는 서로 다른 래스터가 필요합니다.",
    "✓ All {n} variables matched.":         "✓ 모든 {n}개 변수가 매칭됐습니다.",
    "Auto-matched {n}/{total} by name. Pick layers for the rest.":
        "이름으로 {n}/{total} 개를 자동 매칭했습니다. 나머지는 직접 선택하세요.",
    "Loaded file has no QMaxent metadata "
    "(was it saved by this plugin?).":
        "선택한 파일에 QMaxent 메타데이터가 없습니다 "
        "(이 플러그인이 저장한 .pkl인지 확인하세요).",
    "Model load cancelled.":                "모델 불러오기를 취소했습니다.",
    "✓ Model loaded: {name}  ({n} variables)":
        "✓ 모델 로드 완료: {name}  (변수 {n}개)",

    # ── Status summary ──────────────────────────────────────────────────────
    "presence={n}":                         "출현={n}",
    "background={n}":                       "배경={n}",
    "train AUC={v:.4f}":                    "훈련 AUC={v:.4f}",
    "CV AUC={v:.4f}":                       "CV AUC={v:.4f}",

    # ── Priority Sites for Survey ──────────────────────────────────────────
    "Survey Site Selection":                "조사지점 선정",

    "Threshold method:":                    "임계값 방법:",
    "10th percentile training presence (T10; Pearson 2007)":
        "10퍼센타일 훈련 출현 (T10; Pearson 2007)",
    "Minimum training presence (MTP; Pearson 2007)":
        "최소 훈련 출현 (MTP; Pearson 2007)",
    "Maximum sum of sensitivity + specificity (MaxSSS; Liu 2013)":
        "민감도+특이도 최대합 (MaxSSS; Liu 2013)",
    "Custom value...":                      "사용자 지정...",
    "Computed threshold value:":            "계산된 임계값:",

    "Number of survey sites:":              "조사지점 수:",
    "Min. distance from existing presences (m):":
        "기존 출현지로부터 최소 거리 (m):",
    "Min. distance between sites (m):":     "지점 간 최소 거리 (m):",

    "Add administrative address (OpenStreetMap)":
        "행정구역 주소 자동 추가 (OpenStreetMap)",

    "Output vector layer:":                 "출력 벡터 layer:",
    "Output path (.gpkg)":                  "출력 경로 (.gpkg)",
    "GeoPackage (*.gpkg)":                  "GeoPackage (*.gpkg)",

    "▶  Select Survey Sites":               "▶  조사지점 선정",
    "Starting...":                          "시작 중...",
    "Failed.":                              "실패.",
    "No sites extracted.":                  "추출된 지점 없음.",

    "Train a model first (or load an existing .pkl).":
        "먼저 모델을 학습하거나 기존 .pkl 을 로드해 주세요.",
    "Run a spatial projection first — survey site selection needs a "
    "prediction raster.\n\nTip: ④ Results → Spatial Projection → "
    "▶ Run Spatial Projection.":
        "먼저 공간 예측을 수행해 주세요. 조사지점 선정에는 예측 래스터가 "
        "필요합니다.\n\n안내: ④ Results → Spatial Projection → "
        "▶ Run Spatial Projection.",
    "No presence layer selected (① Data tab).":
        "출현 layer 가 선택되지 않았습니다 (① Data 탭).",
    "Could not read presence layer:\n{e}":
        "출현 layer 를 읽을 수 없습니다:\n{e}",
    "Presence layer has no point features.":
        "출현 layer 에 포인트 피처가 없습니다.",
    "Reverse geocoding {n} sites at 1 request/second will take about "
    "{mins}m {rem}s. The progress bar will report each step.":
        "{n} 지점을 1초당 1건 속도로 역지오코딩하는 데 약 {mins}분 "
        "{rem}초가 소요됩니다. 진행률 바에서 단계별로 확인할 수 있습니다.",
    "Survey site selection failed:\n{msg}":
        "조사지점 선정 실패:\n{msg}",
    "Could not write output:\n{e}":
        "출력 파일을 쓸 수 없습니다:\n{e}",
    "Could not auto-load survey sites layer: {e}":
        "조사지점 layer 를 자동 로드할 수 없습니다: {e}",
    "✓ {n} survey sites selected ({m} = {t:.4f}); "
    "{g}/{n} geocoded. Output: {p}":
        "✓ 조사지점 {n}개 선정 완료 ({m} = {t:.4f}); "
        "{g}/{n} 지오코딩 완료. 출력: {p}",
    "⚠ {dropped} of {total} survey sites could not be "
    "written to the GeoPackage and were dropped.":
        "⚠ 조사지점 {total}개 중 {dropped}개를 GeoPackage 에 "
        "쓰지 못해 제외되었습니다.",

    # ── v0.1.0 newly added strings ──────────────────────────────────────────
    # Tab labels that gained the ⑤ prefix or were renamed.
    "⑤ Survey Site Selection":              "⑤ 조사지점 선정",

    # Priority Sites tab — group titles after numeric prefixes were dropped.
    "Sampling strategy":                     "샘플링 전략",
    "Reverse geocoding":                     "역지오코딩",
    "Output":                                "출력",

    "Uses OpenStreetMap Nominatim. No API key required. "
    "Rate limit 1 req/sec is applied automatically. "
    "Results carry © OpenStreetMap contributors attribution.":
        "OpenStreetMap Nominatim 사용. API 키 불필요. "
        "1 req/sec 속도 제한이 자동 적용됩니다. "
        "결과는 © OpenStreetMap 기여자 표시를 포함합니다.",

    # Priority Sites — auto-add label simplified (labels removed).
    "Auto-add to QGIS project":              "QGIS 프로젝트에 자동 추가",

    # Priority Sites — main-thread geocoding progress messages.
    "Reverse geocoding 0/{n}…":              "역지오코딩 0/{n}…",
    "Reverse geocoding {i}/{n}…":            "역지오코딩 {i}/{n}…",
    "Survey site selection failed:\n{e}\n\n"
    "Full traceback in: View → Panels → Log "
    "Messages → QMaxent.":
        "조사지점 선정 실패:\n{e}\n\n"
        "자세한 traceback 확인: View → Panels → Log "
        "Messages → QMaxent.",

    # Spatial Projection — chart-export checkbox + tooltip.
    "Save analysis charts as PNG "
    "(Response Curves, ROC, Jackknife, Permutation)":
        "분석 차트를 PNG로 저장 "
        "(Response Curves, ROC, Jackknife, Permutation)",
    "When the projection finishes, four sets of PNG files are "
    "written next to the GeoTIFF:\n"
    "  • <name>_response_curves.png — one image with all response curves\n"
    "  • <name>_roc.png — ROC panel (training + CV folds + mean)\n"
    "  • <name>_jackknife.png — variable-importance bars (jackknife)\n"
    "  • <name>_permutation.png — variable-importance bars (permutation)\n"
    "Uncheck to skip this step entirely.":
        "투영이 완료되면 GeoTIFF 옆에 4개 PNG 파일이 생성됩니다:\n"
        "  • <name>_response_curves.png — 모든 변수의 응답 곡선\n"
        "  • <name>_roc.png — ROC 패널 (학습 + CV folds + 평균)\n"
        "  • <name>_jackknife.png — 변수 중요도 막대 (jackknife)\n"
        "  • <name>_permutation.png — 변수 중요도 막대 (permutation)\n"
        "체크 해제 시 이 단계 전체를 건너뜁니다.",

    # Spatial Projection — pre-flight messages added in v0.1.0.
    "Preflight: sampling rasters...":        "사전 점검: 래스터 샘플링 중...",
    "Projection cancelled.":                 "투영이 취소되었습니다.",
    "Projection blocked: unknown categorical codes":
        "투영 중단: 알 수 없는 categorical 코드",
    "The new rasters contain categorical codes that "
    "the model has never seen during training, so "
    "the projection cannot run — elapid's encoder "
    "would reject them mid-projection.\n\n"
    "{details}\n\n"
    "To proceed: either clip the projection extent "
    "to remove those areas, or retrain the model on "
    "a region that includes those categories.":
        "새 래스터에 모델이 학습 시 본 적 없는 categorical 코드가 "
        "포함되어 있어 투영을 진행할 수 없습니다 — elapid 인코더가 "
        "투영 중 해당 코드를 거부합니다.\n\n"
        "{details}\n\n"
        "해결 방법: 투영 영역을 잘라 해당 지역을 제외하거나, "
        "그 카테고리를 포함하는 영역에서 모델을 다시 학습하세요.",
    "Environmental extrapolation":           "환경 외삽 (extrapolation)",
    "Some new rasters extend beyond the model's "
    "training ranges. Predictions outside the "
    "training envelope are extrapolations and may "
    "be unreliable (Elith et al. 2010).\n\n"
    "{details}\n\n"
    "Proceed with the projection anyway?":
        "일부 래스터가 모델의 학습 범위를 벗어납니다. "
        "학습 영역 밖의 예측은 외삽(extrapolation)이며 "
        "신뢰도가 낮을 수 있습니다 (Elith et al. 2010).\n\n"
        "{details}\n\n"
        "그래도 투영을 진행하시겠습니까?",

    # Harmonize / consistency check status messages.
    "Status: add at least one raster, then click Check Raster Consistency.":
        "상태: 래스터를 1개 이상 추가한 후 Check Raster Consistency 를 클릭하세요.",
    "Status: harmonization cancelled by user.":
        "상태: 사용자가 래스터 조화 작업을 취소했습니다.",

    # Output folder shortcut.
    "Open folder in file manager":           "파일 관리자에서 폴더 열기",

    # ── Discovery vs Validation mode (UI redesign) ──────────────────────────
    "Survey purpose":                        "조사 목적",
    "High-suitability search: look for new populations in "
    "unsurveyed areas":
        "고적합도 탐색: 미조사 지역에서 새 개체군 찾기",
    "Gradient-stratified sampling: check the model along its "
    "suitability gradient":
        "적합도 구간별 층화 표집: 예측 적합도 구간 전반에서 모델 확인",
    "Sample sites within a high-suitability band, focused on "
    "the most likely habitat for the species.":
        "고적합도 구간 내에서 지점을 샘플링하여 가장 유력한 "
        "서식지에 조사 노력을 집중합니다.",
    "Divide the cells above a threshold into four suitability "
    "quartiles and sample the same number of sites from each "
    "(Rhoden et al. 2017). Lower-suitability sites are included "
    "on purpose, so field results can show whether observed "
    "occurrence follows the predicted gradient. The threshold "
    "only sets the sampling frame; no binary map is produced.":
        "임계값 이상인 셀을 적합도 4분위로 나누고 각 구간에서 같은 "
        "수의 지점을 뽑습니다 (Rhoden et al. 2017). 낮은 적합도 "
        "지점도 일부러 포함하므로, 현장 조사 결과로 실제 출현이 "
        "예측 적합도 구간을 따르는지 확인할 수 있습니다. 임계값은 "
        "표집 범위만 정하며, 이진 지도를 만들지 않습니다.",
    "High-suitability search settings":      "고적합도 탐색 설정",
    "Gradient-stratified sampling settings": "구간별 층화 표집 설정",
    "Minimum suitability:":                  "최소 적합도:",
    "Cells with suitability ≥ this value form the candidate "
    "pool. Default is auto-filled to (raster max × 0.9) when "
    "the prediction raster is selected.":
        "적합도가 이 값 이상인 픽셀이 후보 풀이 됩니다. "
        "예측 래스터가 선택되면 (래스터 최댓값 × 0.9) 값으로 "
        "자동 채워집니다.",
    "Sampling order:":                       "샘플링 순서:",
    "Random":                                "무작위",
    "Top-N (highest first)":                 "Top-N (적합도 높은 순)",
    "Threshold value is 0 or unset. Enter a value > 0 "
    "or pick a different threshold method.":
        "임계값이 0이거나 설정되지 않았습니다. 0보다 큰 값을 입력하거나 "
        "다른 임계값 방법을 선택하세요.",

    # ── v0.1.7 additions ────────────────────────────────────────────────────
    # Setup dock — About block (now with Homepage and Manual rows).
    "<b>QMaxent</b> {version}<br>"
    "Author: Byeong-Hyeok Yu &lt;bhyu@knps.or.kr&gt;<br>"
    "License: MIT — Copyright © 2026 Byeong-Hyeok Yu<br>"
    "Homepage: "
    "<a href=\"https://osgeokr.github.io/qmaxent/\">"
    "osgeokr.github.io/qmaxent</a><br>"
    "Manual: "
    "<a href=\"https://osgeokr.github.io/qmaxent/manual/\">"
    "osgeokr.github.io/qmaxent/manual</a><br>"
    "Repository: "
    "<a href=\"https://github.com/osgeokr/qmaxent\">"
    "github.com/osgeokr/qmaxent</a>":
        "<b>QMaxent</b> {version}<br>"
        "저자: Byeong-Hyeok Yu &lt;bhyu@knps.or.kr&gt;<br>"
        "라이선스: MIT — Copyright © 2026 Byeong-Hyeok Yu<br>"
        "홈페이지: "
        "<a href=\"https://osgeokr.github.io/qmaxent/\">"
        "osgeokr.github.io/qmaxent</a><br>"
        "매뉴얼: "
        "<a href=\"https://osgeokr.github.io/qmaxent/manual/\">"
        "osgeokr.github.io/qmaxent/manual</a><br>"
        "저장소: "
        "<a href=\"https://github.com/osgeokr/qmaxent\">"
        "github.com/osgeokr/qmaxent</a>",

    # Setup dock — Dependencies block size update.
    "<b>Dependencies:</b><br>"
    "QMaxent installs its dependencies into an isolated virtual "
    "environment so they do not affect QGIS.<br><br>"
    "One-time setup installs:<br>"
    "&nbsp;&nbsp;• elapid (Maxent engine)<br>"
    "&nbsp;&nbsp;• rasterio, geopandas (spatial I/O)<br>"
    "&nbsp;&nbsp;• scikit-learn, scipy, numpy<br>"
    "&nbsp;&nbsp;• matplotlib (result plots)<br><br>"
    "Approximate size: ~590 MB":
        "<b>의존성:</b><br>"
        "QMaxent는 QGIS에 영향을 주지 않도록 의존성을 격리된 가상 환경에 "
        "설치합니다.<br><br>"
        "최초 설치 항목:<br>"
        "&nbsp;&nbsp;• elapid (Maxent 엔진)<br>"
        "&nbsp;&nbsp;• rasterio, geopandas (공간 I/O)<br>"
        "&nbsp;&nbsp;• scikit-learn, scipy, numpy<br>"
        "&nbsp;&nbsp;• matplotlib (결과 플롯)<br><br>"
        "디스크 용량: 약 590 MB",

    # Data tab — Export for external Maxent radio labels (renamed).
    "Samples + Raster (samples CSV + .asc layers)":
        "Samples + Raster (샘플 CSV + .asc 레이어)",
    "SWD (CSV pair, extracted values)":
        "SWD (CSV 쌍, 추출된 값)",
    "A short samples CSV (Species, Longitude, Latitude only) "
    "plus one ESRI ASCII Grid (.asc) per environmental raster "
    "in a layers/ folder. maxent.jar fits the model AND "
    "produces a projection raster in a single run. Larger "
    "files but ready to use without additional arguments.":
        "샘플 CSV (Species, Longitude, Latitude만)와 환경 래스터마다 "
        "하나씩 .asc (ESRI ASCII Grid) 파일을 layers/ 폴더에 저장합니다. "
        "maxent.jar가 한 번의 실행으로 모델 적합과 예측 래스터 생성을 "
        "모두 수행합니다. 파일 크기는 더 크지만 추가 인자 없이 바로 "
        "사용할 수 있습니다.",
    "Two CSVs (presence.csv + background.csv) with environmental "
    "values pre-extracted at each point. maxent.jar will use "
    "these exact points and values — no further sampling. "
    "Smaller files, but produces no projection raster unless "
    "you also pass projectionlayers= to maxent.jar.":
        "두 개의 CSV 파일 (presence.csv + background.csv)에 각 지점의 "
        "환경 값이 미리 추출되어 있습니다. maxent.jar는 이 정확한 지점과 "
        "값을 그대로 사용하며 추가 샘플링을 하지 않습니다. 파일 크기는 "
        "작지만 projectionlayers= 인자를 별도로 전달하지 않으면 예측 "
        "래스터가 생성되지 않습니다.",
    "Exporting samples + raster...":
        "Samples + Raster 내보내는 중...",
    "Samples + Raster export complete.\n\n"
    "Samples:   {s} ({np} rows)\n"
    "Layers:    {l} ({nr} ASCII grids)\n"
    "README:    {r}\n\n"
    "The README contains the maxent.jar command "
    "line to run on this dataset.":
        "Samples + Raster 내보내기 완료.\n\n"
        "샘플:    {s} ({np}개 행)\n"
        "레이어:  {l} ({nr}개 ASCII grid)\n"
        "README:  {r}\n\n"
        "이 데이터셋에 대한 maxent.jar 실행 명령은 "
        "README 파일에 있습니다.",

    # Results sub-tabs — explanation strips (Response Curves, Jackknife,
    # Permutation Importance). All three render as plain prose in
    # v0.1.7 — the grey background on the Permutation strip was
    # removed for visual consistency.
    "Marginal effect: how the predicted suitability changes "
    "across the range of one variable while the other "
    "variables are held at their training-set means. The "
    "Y-axis reads as relative habitat suitability (cloglog: "
    "0 to 1, saturates near 1 in the most suitable region). "
    "The shaded green band marks the variable's training-data "
    "range — curves outside it are extrapolation and should "
    "be interpreted with caution; the dotted line marks the "
    "training-data mean. Useful for inspecting whether the "
    "model has learned ecologically plausible shapes (e.g. "
    "unimodal temperature optima) and for spotting variables "
    "whose curves are nearly flat — candidates for removal "
    "in a parsimonious model.":
        "주변 효과 (marginal effect): 다른 변수를 학습 데이터의 평균값으로 "
        "고정한 상태에서, 하나의 변수가 변할 때 예측 적합도가 어떻게 "
        "변하는지 보여줍니다. Y축은 상대적 서식지 적합도 (cloglog: 0~1, "
        "가장 적합한 영역에서 1에 가까이 포화)입니다. 녹색 음영은 해당 "
        "변수의 학습 데이터 범위로, 음영 밖의 곡선은 외삽 영역이므로 "
        "해석에 주의해야 합니다. 점선은 학습 데이터의 평균값입니다. "
        "모델이 생태학적으로 타당한 형태 (예: 단봉형 온도 최적값)를 "
        "학습했는지 확인하고, 곡선이 거의 평평한 변수 — 단순화된 "
        "모델에서 제거 후보 — 를 발견하는 데 유용합니다.",
    "Retraining test: trains the model with each variable "
    "alone (per-variable AUC) and with each variable removed "
    "(per-variable drop in AUC), then averages across CV "
    "folds. Robust to correlated variables — unlike "
    "permutation importance — because each retrained model "
    "sees a different variable set. Slower (requires N×2 "
    "retrains) but the standard Maxent variable-importance "
    "diagnostic since Phillips et al. (2006).":
        "재학습 테스트: 각 변수 단독 (변수별 AUC), 각 변수 제외 "
        "(변수별 AUC 감소량)으로 모델을 학습한 뒤 CV fold에 걸쳐 "
        "평균을 냅니다. 매 재학습마다 변수 집합이 달라지므로 — "
        "permutation importance와 달리 — 상관관계가 있는 변수들에도 "
        "강건합니다. 학습 횟수가 많아 (N×2회 재학습) 느리지만 Phillips "
        "et al. (2006) 이래 Maxent의 표준 변수 중요도 진단입니다.",
    # The Permutation Importance description was already translated in
    # earlier versions; no change needed here.

    # Run Maxent finish — training log auto-save status line.
    "Training log saved: {path}":
        "훈련 로그 저장됨: {path}",
    "(Could not save training log: {e})":
        "(훈련 로그 저장 실패: {e})",

    # Save log as... tooltip (auto-save location wording change).
    "Save the entire training log to a text file at a "
    "location of your choice. This is independent of the "
    "auto-save next to model.pkl.":
        "전체 훈련 로그를 원하는 위치에 텍스트 파일로 저장합니다. "
        "model.pkl 옆에 자동 저장되는 파일과는 별개입니다.",

    # ── v0.1.8: raster CRS checks and Data-list sync ────────────────────────
    "Status: ⚠ CRS problem in {n} raster(s): {names}. "
    "See the message for how to fix it.":
        "상태: ⚠ 래스터 {n}개의 좌표계(CRS)에 문제가 있습니다: {names}. "
        "해결 방법은 안내창을 확인하세요.",
    "Status: {n} raster(s) left the QGIS project and were "
    "removed from this list. Click Check Raster Consistency "
    "again.":
        "상태: QGIS 프로젝트에서 빠진 래스터 {n}개를 목록에서 "
        "제거했습니다. 래스터 일관성 검사를 다시 실행하세요.",
    "The current QGIS project has no raster layers.\n\n"
    "Load your environmental rasters first (Layer > Add "
    "Layer > Add Raster Layer..., or drag the files onto "
    "the map), then click \"Add from project\" again.":
        "현재 QGIS 프로젝트에 래스터 레이어가 없습니다.\n\n"
        "먼저 환경변수 래스터를 불러온 뒤(레이어 > 레이어 추가 > "
        "래스터 레이어 추가, 또는 파일을 지도에 끌어다 놓기) "
        "\"프로젝트에서 추가\"를 다시 누르세요.",
    "Status: all project rasters are already in the list.":
        "상태: 프로젝트의 래스터가 모두 이미 목록에 있습니다.",
    "In the ① Data tab, load rasters into the QGIS "
    "project and click \"Add from project\".":
        "① 데이터 탭에서 래스터를 QGIS 프로젝트에 불러온 뒤 "
        "\"프로젝트에서 추가\"를 누르세요.",

    # ── v0.2.0 additions ───────────────────────────────────────────────────
    'A table with longitude / latitude or X / Y columns, e.g. a GBIF download.':
        '경도/위도 또는 X/Y 열이 있는 표 (예: GBIF 내려받기 자료).',
    'Add raster files':
        '래스터 파일 추가',
    'Add raster files...':
        '래스터 파일 추가...',
    'Address language:':
        '주소 언어:',
    'Any point format QGIS can read: GeoPackage, Shapefile, GeoJSON, KML, GML, FlatGeobuf, ...':
        'QGIS가 읽을 수 있는 모든 점 형식: GeoPackage, Shapefile, GeoJSON, KML, GML, FlatGeobuf 등',
    'Any single-band raster GDAL can read: GeoTIFF, ESRI ASCII (.asc), raster .grd, ERDAS .img, VRT, NetCDF subdatasets, ...':
        'GDAL이 읽을 수 있는 단일 밴드 래스터: GeoTIFF, ESRI ASCII(.asc), 래스터 .grd, ERDAS .img, VRT, NetCDF 하위 데이터셋 등',
    'Browse...':
        '찾아보기...',
    'Choose a coordinate reference system.':
        '좌표계를 선택하세요.',
    'Choose an existing CSV / TXT file.':
        '존재하는 CSV/TXT 파일을 선택하세요.',
    'Choose two different columns for X and Y.':
        'X와 Y에 서로 다른 열을 선택하세요.',
    'Coordinate reference system:':
        '좌표계:',
    'Decimal-degree tables (e.g. GBIF decimalLongitude / decimalLatitude) use EPSG:4326. The layer is added to the project and selected as the presence layer.':
        '십진 경위도 표(예: GBIF의 decimalLongitude/decimalLatitude)는 EPSG:4326을 씁니다. 레이어는 프로젝트에 추가되고 출현 레이어로 선택됩니다.',
    'Delimited text (*.csv *.txt *.tsv);;All files (*)':
        '구분 텍스트 (*.csv *.txt *.tsv);;모든 파일 (*)',
    'Delimiter:':
        '구분자:',
    'English':
        '영어',
    'Evaluate on:':
        '평가 자료:',
    'File:':
        '파일:',
    'Held-out CV test folds (all folds pooled)':
        '교차검증 검증 폴드 (전체 폴드 합산)',
    "Language of the administrative names returned by OpenStreetMap. Local names use each country's own language (e.g. Spanish in the Dominican Republic).":
        'OpenStreetMap에서 받아 오는 행정구역 이름의 언어입니다. 현지 이름은 각 나라의 언어를 씁니다(예: 도미니카공화국은 스페인어).',
    'Load CSV (X/Y columns)...':
        'CSV 불러오기 (X/Y 열)...',
    'Load presence points from CSV':
        'CSV에서 출현점 불러오기',
    'Local names':
        '현지 이름',
    'No points could be read. Check the delimiter and that the X / Y columns contain numbers.':
        '점을 읽지 못했습니다. 구분자와 X/Y 열에 숫자가 들어 있는지 확인하세요.',
    'Open point file':
        '점 파일 열기',
    'Open point file...':
        '점 파일 열기...',
    'QGIS could not open this file.':
        'QGIS가 이 파일을 열 수 없습니다.',
    'QGIS interface language':
        'QGIS 화면 언어',
    'QMaxent uses one raster band per environmental variable, but these rasters have several bands:\n{names}\n\nSplit them into single-band files first, e.g. Processing > GDAL > Raster conversion > Rearrange bands (one band per output), then add the single-band files.':
        'QMaxent는 환경변수 하나에 래스터 밴드 하나를 씁니다. 다음 래스터는 밴드가 여러 개입니다:\n{names}\n\n먼저 단일 밴드 파일로 나눈 뒤 추가하세요. 예: 프로세싱 > GDAL > 래스터 변환 > 밴드 재배열(Rearrange bands)로 밴드마다 파일 하나씩 저장.',
    'Rasters (*.tif *.tiff *.asc *.grd *.img *.vrt *.nc *.bil *.sdat *.rst);;All files (*)':
        '래스터 (*.tif *.tiff *.asc *.grd *.img *.vrt *.nc *.bil *.sdat *.rst);;모든 파일 (*)',
    'Run Maxent':
        'Maxent 실행',
    'Select environmental rasters':
        '환경변수 래스터 선택',
    'Select presence point file':
        '출현점 파일 선택',
    'Select presence table':
        '출현자료 표 선택',
    'Status: rasters added. Click Check Raster Consistency.':
        '상태: 래스터를 추가했습니다. 래스터 일관성 검사를 실행하세요.',
    'These files could not be opened as rasters:\n{f}':
        '다음 파일은 래스터로 열 수 없습니다:\n{f}',
    'This layer does not contain points. QMaxent needs presence records as points (one point per record).':
        '이 레이어에는 점이 없습니다. QMaxent는 출현 기록을 점(기록 하나에 점 하나)으로 받습니다.',
    'Training data (maxent.jar convention)':
        '학습 자료 (maxent.jar 방식)',
    'Training data: the full model is evaluated on all training presences and background points, as maxent.jar does. Use this to compare variable rankings with maxent.jar studies.\nHeld-out CV test folds: each cross-validation fold model is evaluated on its own test fold and the results of all folds are pooled. This shows how much predictive performance on new locations depends on each variable. Requires K-Fold or Checkerboard cross-validation.':
        '학습 자료: 전체 모델을 모든 학습 출현점과 배경점에 적용해 평가합니다(maxent.jar 방식). maxent.jar 연구와 변수 순위를 비교할 때 쓰세요.\n교차검증 검증 폴드: 폴드마다 만든 모델을 해당 검증 폴드에 적용하고 전체 폴드 결과를 합칩니다. 새로운 지역에 대한 예측 성능이 각 변수에 얼마나 의존하는지 보여 줍니다. K-Fold 또는 Checkerboard 교차검증이 필요합니다.',
    "Uses the default feature classes of maxnet, the R "
    "implementation of Maxent by its authors (Phillips et al. "
    "2017), based on the number of presence points: fewer than "
    "10 = linear; 10 to 14 = + quadratic; 15 to 79 = + hinge; "
    "80 or more = + product. Threshold features are not used "
    "automatically (as in maxnet); select them under Manual "
    "selection if needed.\n"
    "This is a default, not a guarantee of the best model: the "
    "most suitable feature classes depend on the data. Compare "
    "alternatives with Manual selection and cross-validation, "
    "or with a model-selection tool such as ENMeval.":
        "Maxent 개발자들의 R 구현인 maxnet의 기본 피처 규칙(Phillips et al. 2017)을 "
        "출현점 수에 따라 적용합니다: 10개 미만 = linear, 10~14개 = + quadratic, "
        "15~79개 = + hinge, 80개 이상 = + product. threshold 피처는 maxnet과 같이 "
        "자동으로 쓰지 않으며, 필요하면 수동 선택에서 고르세요.\n"
        "이 규칙은 기본값일 뿐 최적 모델을 보장하지 않습니다. 가장 알맞은 피처 유형은 "
        "자료에 따라 다르므로, 수동 선택과 교차검증으로 비교하거나 ENMeval 같은 모델 "
        "선택 도구를 함께 쓰세요.",
    'Vector files (*.gpkg *.shp *.geojson *.json *.kml *.kmz *.gml *.fgb *.sqlite);;All files (*)':
        '벡터 파일 (*.gpkg *.shp *.geojson *.json *.kml *.kmz *.gml *.fgb *.sqlite);;모든 파일 (*)',
    'X / longitude column:':
        'X / 경도 열:',
    'Y / latitude column:':
        'Y / 위도 열:',
}
