#pragma once
// Keep UI choice separate from the lyric translation and binary window schema.
namespace UiLang {
enum { Auto, Hans, Hant, English, Japanese, Korean, Spanish, Portuguese, Count };
static const wchar_t* const names[]={L"",L"简体中文",L"繁體中文",L"English",L"日本語",L"한국어",L"Español",L"Português"};
static const wchar_t* const locales[]={L"",L"zh-CN",L"zh-TW",L"en-US",L"ja-JP",L"ko-KR",L"es-ES",L"pt-BR"};
static int pref=Auto;
static wchar_t path[2100]={};
int detect(LANGID lang){
 switch(PRIMARYLANGID(lang)){
 case LANG_CHINESE:{
  int sub=SUBLANGID(lang);
  return sub==1||sub==3||sub==5||sub==31?Hant:Hans;
 }
 case LANG_JAPANESE:return Japanese;
 case LANG_KOREAN:return Korean;
 case LANG_SPANISH:return Spanish;
 case LANG_PORTUGUESE:return Portuguese;
 default:return English;
 }
}
static int current=detect(GetUserDefaultUILanguage());
void load(){
 pref=Auto;
 FILE* f=_wfopen(path,L"rb");
 if(f){
  int n=fgetc(f)-'0';
  if(n>0&&n<Count&&fgetc(f)==EOF)pref=n;
  fclose(f);
 }
 current=pref?pref:detect(GetUserDefaultUILanguage());
}
bool save(int n){
 if(n<0||n>=Count||!path[0])return false;
 wchar_t temp[2110];swprintf(temp,2110,L"%ls.tmp",path);
 FILE* f=_wfopen(temp,L"wb");
 if(!f)return false;
 bool ok=fputc('0'+n,f)!=EOF;
 if(fclose(f)||!ok||!MoveFileExW(temp,path,MOVEFILE_REPLACE_EXISTING)){
  DeleteFileW(temp);return false;
 }
 pref=n;current=n?n:detect(GetUserDefaultUILanguage());
 return true;
}
// Simplified Chinese key, Traditional Chinese, English, Japanese, Korean, Spanish, Portuguese.
const wchar_t* tr(const wchar_t* key){
 static const wchar_t* const rows[][Count-1]={
  {L"界面语言", L"介面語言", L"App language", L"表示言語", L"화면 언어", L"Idioma de la interfaz", L"Idioma da interface"},
  {L"界面语言 · Language", L"介面語言 · Language", L"Language", L"表示言語 · Language", L"언어 · Language", L"Idioma · Language", L"Idioma · Language"},
  {L"跟随 Windows", L"跟隨 Windows", L"Use Windows language", L"Windows に合わせる", L"Windows 언어 사용", L"Usar idioma de Windows", L"Usar idioma do Windows"},
  {L"不影响歌词原文或译文语言", L"不影響歌詞原文或譯文語言", L"Lyrics and translations stay unchanged", L"歌詞と翻訳の言語は変わりません", L"가사와 번역 언어는 그대로 유지됩니다", L"No cambia la letra ni su traducción", L"A letra e a tradução não mudam"},
  {L"词漾  VerseGlide", L"詞漾  VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide"},
  {L"词漾 · VerseGlide", L"詞漾 · VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide", L"VerseGlide"},
  {L"词漾 · VerseGlide · 设置", L"詞漾 · VerseGlide · 設定", L"VerseGlide · Settings", L"VerseGlide · 設定", L"VerseGlide · 설정", L"VerseGlide · Ajustes", L"VerseGlide · Configurações"},
  {L"词漾 · VerseGlide · 右键打开设置与解锁", L"詞漾 · VerseGlide · 右鍵打開設定與解鎖", L"VerseGlide · Right-click for settings and unlock", L"VerseGlide · 右クリックで設定とロック解除", L"VerseGlide · 우클릭으로 설정 및 잠금 해제", L"VerseGlide · Clic derecho para ajustar o desbloquear", L"VerseGlide · Clique direito para configurar ou desbloquear"},
  {L"未保存", L"未保存", L"Unsaved", L"未保存", L"저장 안 됨", L"Sin guardar", L"Não salvo"},
  {L"解除锁定", L"解除鎖定", L"Unlock", L"解除", L"잠금 해제", L"Desbloquear", L"Destravar"},
  {L"锁定歌词", L"鎖定歌詞", L"Lock", L"ロック", L"잠금", L"Bloquear", L"Travar"},
  {L"显示歌词", L"顯示歌詞", L"Show lyrics", L"歌詞を表示", L"가사 표시", L"Mostrar letra", L"Mostrar letra"},
  {L"译文语言", L"譯文語言", L"Translation", L"翻訳言語", L"번역 언어", L"Traducción", L"Tradução"},
  {L"歌词动效", L"歌詞動效", L"Animate lyrics", L"歌詞のアニメーション", L"가사 애니메이션", L"Animar letra", L"Animar letra"},
  {L"自动", L"自動", L"Auto", L"自動", L"자동", L"Auto", L"Auto"},
  {L"靠左", L"靠左", L"Left", L"左", L"왼쪽", L"Izq.", L"Esq."},
  {L"居中", L"居中", L"Center", L"中央", L"가운데", L"Centro", L"Centro"},
  {L"靠右", L"靠右", L"Right", L"右", L"오른쪽", L"Der.", L"Dir."},
  {L"紧凑", L"緊湊", L"Narrow", L"狭い", L"좁게", L"Estrecho", L"Estreita"},
  {L"标准", L"標準", L"Normal", L"標準", L"보통", L"Normal", L"Normal"},
  {L"宽松", L"寬松", L"Wide", L"広い", L"넓게", L"Ancho", L"Larga"},
  {L"对齐方式", L"對齊方式", L"Alignment", L"配置", L"정렬", L"Alineación", L"Alinhamento"},
  {L"每行宽度", L"每行寬度", L"Line width", L"行の幅", L"줄 너비", L"Ancho", L"Largura"},
  {L"整体大小", L"整體大小", L"Scale", L"サイズ", L"크기", L"Escala", L"Escala"},
  {L"恢复默认大小", L"恢復預設大小", L"Reset size", L"サイズをリセット", L"기본 크기", L"Restablecer tamaño", L"Tamanho padrão"},
  {L"移回主屏", L"移回主螢幕", L"Move to main screen", L"メイン画面に戻す", L"주 화면으로 이동", L"Pantalla principal", L"Tela principal"},
  {L"歌词行距", L"歌詞行距", L"Spacing", L"行間", L"줄 간격", L"Interlineado", L"Entrelinhas"},
  {L"经典", L"經典", L"Classic", L"標準", L"기본", L"Clásica", L"Clássica"},
  {L"轻盈", L"輕盈", L"Light", L"細字", L"얇게", L"Fina", L"Leve"},
  {L"宋体", L"宋體", L"Serif", L"明朝", L"명조", L"Serif", L"Serif"},
  {L"粗黑", L"粗黑", L"Bold", L"太字", L"굵게", L"Negrita", L"Negrito"},
  {L"透明", L"透明", L"Clear", L"透明", L"투명", L"Sin fondo", L"Sem fundo"},
  {L"玻璃", L"玻璃", L"Glass", L"ガラス", L"유리", L"Cristal", L"Vidro"},
  {L"纯色", L"純色", L"Solid", L"単色", L"단색", L"Sólido", L"Sólido"},
  {L"字体", L"字型", L"Font", L"フォント", L"글꼴", L"Fuente", L"Fonte"},
  {L"歌词颜色", L"歌詞顏色", L"Text color", L"文字色", L"글자색", L"Texto", L"Texto"},
  {L"背景颜色", L"背景顏色", L"Fill color", L"背景色", L"배경색", L"Relleno", L"Cor"},
  {L"歌词不透明度", L"歌詞不透明度", L"Text opacity", L"文字の濃さ", L"글자 불투명도", L"Opacidad", L"Opacidade"},
  {L"上下句虚化", L"上下句虛化", L"Line blur", L"前後のぼかし", L"주변 흐림", L"Desenfoque", L"Desfoque"},
  {L"背景", L"背景", L"Background", L"背景", L"배경", L"Fondo", L"Fundo"},
  {L"背景不透明度", L"背景不透明度", L"Fill opacity", L"背景の濃さ", L"배경 불투명도", L"Opacidad", L"Opacidade"},
  {L"磨砂强度", L"磨砂強度", L"Frost", L"すりガラス", L"유리 흐림", L"Esmerilado", L"Fosco"},
  {L"仅显示歌词，不添加背景", L"僅顯示歌詞，不添加背景", L"Only lyrics, with no background", L"背景なしで歌詞のみ表示", L"배경 없이 가사만 표시", L"Solo la letra, sin fondo", L"Só a letra, sem fundo"},
  {L"颜色 A 随屏幕明暗切换", L"顏色 A 隨螢幕明暗切換", L"A adjusts text color to the screen", L"A は画面に応じて文字色を変更", L"A는 화면에 맞춰 글자색을 바꿉니다", L"A adapta el texto al fondo", L"A ajusta a cor do texto ao fundo"},
  {L"恢复默认背景", L"恢復預設背景", L"Reset background", L"背景をリセット", L"배경 초기화", L"Restablecer fondo", L"Restaurar fundo"},
  {L"当前播放器", L"目前播放器", L"Player", L"プレーヤー", L"플레이어", L"Reproductor", L"Reprodutor"},
  {L"等待播放", L"等待播放", L"Waiting for playback", L"再生待ち", L"재생 대기 중", L"En espera", L"Aguardando"},
  {L"仅苹果", L"僅蘋果", L"Apple", L"Apple", L"Apple", L"Apple", L"Apple"},
  {L"跟随系统", L"跟隨系統", L"System", L"システム", L"시스템", L"Sistema", L"Sistema"},
  {L"固定当前", L"固定目前", L"Pin player", L"固定", L"고정", L"Fijar", L"Fixar"},
  {L"优先正在播放的音乐，同时播放时苹果优先", L"優先正在播放的音樂，同時播放時蘋果優先", L"Follows playback, preferring Apple Music in a tie", L"再生中の音楽を優先、同時再生時は Apple Music", L"재생 중인 음악 우선, 동시 재생 시 Apple Music 우선", L"Si hay varios activos, se prefiere Apple Music", L"Se vários tocarem, prioriza o Apple Music"},
  {L"仅连接 Apple Music", L"僅連接 Apple Music", L"Only connect to Apple Music", L"Apple Music のみ接続", L"Apple Music에만 연결", L"Solo Apple Music", L"Só Apple Music"},
  {L"优先正在播放的系统媒体会话", L"優先正在播放的系統媒體會話", L"Follow the active Windows media session", L"Windows の再生セッションを優先", L"Windows에서 재생 중인 세션 우선", L"Seguir la sesión activa de Windows", L"Seguir a sessão ativa do Windows"},
  {L"仅连接选定的播放器，切歌时继续跟随", L"僅連接選定的播放器，切歌時繼續跟隨", L"Stay with this player across track changes", L"曲が変わってもこのプレーヤーに固定", L"곡이 바뀌어도 이 플레이어 유지", L"Mantener el reproductor al cambiar de pista", L"Manter o reprodutor ao mudar de faixa"},
  {L"仅用本机缓存", L"僅用本機快取", L"Local files and cache only", L"ローカルファイルとキャッシュのみ", L"로컬 파일 및 캐시만 사용", L"Solo archivos locales y caché", L"Só arquivos locais e cache"},
  {L"自动加载 Apple Music 原词", L"自動載入 Apple Music 原詞", L"Auto-load Apple Music lyrics", L"Apple Music の歌詞を自動読込", L"Apple Music 가사 자동 불러오기", L"Cargar letras de Apple Music", L"Carregar letras do Apple Music"},
  {L"自动加载 Apple Music 原词？\n\n播放时，词漾会读取本机 Apple Music 的同步歌词和下载曲目标识。缺词时可能短暂打开歌词面板，再尝试恢复原状。会向 Apple 发送候选歌曲编号来核对版本。\n\n不上传音频、歌词或账号。选「否」仍可使用其他来源。可在「播放源」随时更改。", L"自動載入 Apple Music 原詞？\n\n播放時，詞漾會讀取本機 Apple Music 的同步歌詞和下載曲目識別碼。缺詞時可能短暫開啟歌詞面板，再嘗試恢復原狀。會向 Apple 傳送候選歌曲編號以核對版本。\n\n不上傳音訊、歌詞或帳號。選「否」仍可使用其他來源。可在「播放源」隨時變更。", L"Automatically load lyrics from Apple Music?\n\nDuring playback, VerseGlide reads local Apple Music timed lyrics and downloaded track IDs. It may briefly open the lyrics panel and then try to restore its previous state. Candidate song IDs are sent to Apple to verify the recording.\n\nNo audio, lyrics or account details are uploaded. Choose No to keep using other sources only. Change this anytime in Sources.", L"Apple Music の歌詞を自動で読み込みますか？\n\n再生中に端末内の Apple Music の同期歌詞とダウンロード曲の ID を読み取ります。歌詞がない場合は歌詞パネルを一時的に開き、元の状態に戻そうとします。照合のため直近の候補曲の ID を Apple に送信します。\n\n音声や歌詞、アカウント情報は送信しません。「いいえ」でも他の取得元は使えます。「再生元」でいつでも変更できます。", L"Apple Music 가사를 자동으로 불러올까요?\n\n재생 중 기기에 저장된 Apple Music 실시간 가사와 다운로드한 곡 ID를 읽습니다. 가사가 없으면 가사 패널을 잠시 연 뒤 원래 상태로 복원합니다. 곡을 확인하기 위해 최근 후보 곡 ID를 Apple에 보냅니다.\n\n오디오, 가사, 계정 정보는 전송하지 않습니다. 아니요를 선택해도 다른 소스는 사용할 수 있습니다. 소스에서 언제든지 변경할 수 있습니다.", L"¿Cargar automáticamente las letras de Apple Music?\n\nDurante la reproducción se leen las letras sincronizadas locales y los ID de las canciones descargadas. Si faltan letras, se puede abrir brevemente el panel y luego intentar restaurarlo. Se envían a Apple los ID de las pistas candidatas recientes para verificar la versión.\n\nNo se envían audio, letras ni datos de cuenta. Si eliges No, las demás fuentes seguirán disponibles. Puedes cambiarlo en Fuentes.", L"Carregar letras do Apple Music automaticamente?\n\nDurante a reprodução, são lidas as letras sincronizadas locais e os IDs das faixas baixadas. Se faltarem letras, o painel pode abrir brevemente e o aplicativo tentará restaurá-lo. Os IDs de faixas candidatas recentes são enviados à Apple para verificar a versão.\n\nNenhum áudio, letra ou dado da conta é enviado. Se escolher Não, as outras fontes continuarão disponíveis. Altere esta opção em Fontes."},
  {L"AMLL 逐字歌词", L"AMLL 逐字歌詞", L"AMLL word timing", L"AMLL の単語同期歌詞", L"AMLL 단어별 가사", L"AMLL por palabra", L"AMLL por palavra"},
  {L"网易云音乐补充歌词", L"網易云音樂補充歌詞", L"NetEase Cloud Music lyrics", L"NetEase Cloud Music の歌詞", L"NetEase Cloud Music 가사", L"Letras de NetEase Cloud Music", L"Letras do NetEase Cloud Music"},
  {L"LRCLIB 同步歌词", L"LRCLIB 同步歌詞", L"LRCLIB synced lyrics", L"LRCLIB の同期歌詞", L"LRCLIB 동기화 가사", L"Letra sincronizada de LRCLIB", L"Letras sincronizadas do LRCLIB"},
  {L"打开本地歌词文件夹", L"打開本地歌詞資料夾", L"Open lyrics folder", L"歌詞フォルダーを開く", L"가사 폴더 열기", L"Abrir carpeta de letras", L"Abrir pasta de letras"},
  {L"按「歌手 - 歌名」命名，支持 TTML、YRC、LRC", L"按「歌手 - 歌名」命名，支持 TTML、YRC、LRC", L"Artist - Title  ·  TTML, YRC, LRC", L"アーティスト - 曲名  ·  TTML、YRC、LRC", L"가수 - 제목  ·  TTML, YRC, LRC", L"Artista - Título  ·  TTML, YRC, LRC", L"Artista - Título  ·  TTML, YRC, LRC"},
  {L"歌词时间", L"歌詞時間", L"Timing", L"歌詞のタイミング", L"가사 타이밍", L"Sincronización", L"Sincronização"},
  {L"提前 0.1 秒", L"提前 0.1 秒", L"0.1 s earlier", L"0.1 秒早く", L"0.1초 앞당김", L"Adelantar 0,1 s", L"Adiantar 0,1 s"},
  {L"归零", L"歸零", L"Reset", L"リセット", L"초기화", L"Reiniciar", L"Zerar"},
  {L"延后 0.1 秒", L"延后 0.1 秒", L"0.1 s later", L"0.1 秒遅く", L"0.1초 늦춤", L"Retrasar 0,1 s", L"Atrasar 0,1 s"},
  {L"当前歌词", L"目前歌詞", L"Current lyrics", L"現在の歌詞", L"현재 가사", L"Letra actual", L"Letra atual"},
  {L"本次联网查询 %lu 次    ·    响应正文 %.1f KiB", L"本次聯網查詢 %lu 次    ·    回應正文 %.1f KiB", L"Requests %lu  ·  Received %.1f KiB", L"検索 %lu 回  ·  受信 %.1f KiB", L"요청 %lu회  ·  수신 %.1f KiB", L"Consultas %lu  ·  Recibido %.1f KiB", L"Consultas %lu  ·  Recebido %.1f KiB"},
  {L"歌词来源", L"歌詞來源", L"Lyrics source", L"歌詞の提供元", L"가사 출처", L"Fuente de la letra", L"Fonte da letra"},
  {L"关闭临时穿透", L"關閉臨時穿透", L"Disable click-through", L"クリック透過を解除", L"클릭 통과 끄기", L"Desactivar paso de clics", L"Desativar passagem de cliques"},
  {L"临时穿透   Ctrl + Alt + L", L"臨時穿透   Ctrl + Alt + L", L"Click-through   Ctrl + Alt + L", L"クリック透過   Ctrl + Alt + L", L"클릭 통과   Ctrl + Alt + L", L"Pasar clics   Ctrl + Alt + L", L"Passar cliques   Ctrl + Alt + L"},
  {L"恢复全部默认设置", L"恢復全部預設設定", L"Reset all settings", L"すべての設定をリセット", L"모든 설정 초기화", L"Restablecer todos los ajustes", L"Restaurar configurações padrão"},
  {L"译文目标语言", L"譯文目標語言", L"Translation language", L"翻訳言語", L"번역 언어", L"Idioma de traducción", L"Idioma da tradução"},
  {L"原词保留原字形，简繁中文不重复显示", L"原詞保留原字形，簡繁中文不重復顯示", L"Keeps original script without duplicate Chinese", L"原文を維持し、簡体字と繁体字の重複を省きます", L"원문을 유지하고 간체와 번체 중복을 피합니다", L"Conserva el original sin duplicar el chino", L"Mantém o original sem duplicar o chinês"},
  {L"只用已有译文，缺译的行保留原词", L"只用已有譯文，缺譯的行保留原詞", L"Lines without translations keep the original", L"翻訳がない行は原文のみ表示します", L"번역이 없는 줄은 원문만 표시합니다", L"Sin traducción se muestra el original", L"Sem tradução, mostra apenas o original"},
  {L"返回", L"返回", L"Back", L"戻る", L"뒤로", L"Volver", L"Voltar"},
  {L"恢复全部默认设置？", L"恢復全部預設設定？", L"Reset all settings?", L"すべてリセットしますか？", L"모든 설정을 초기화할까요?", L"¿Restablecer los ajustes?", L"Restaurar configurações?"},
  {L"将重置布局、语言、外观和同步偏移，", L"將重設版面、語言、外觀和同步偏移，", L"Resets layout, language, style and timing.", L"配置、言語、外観と同期をリセットします。", L"배치, 언어, 모양과 타이밍을 초기화합니다.", L"Restablece diseño, idioma, estilo y sincronía.", L"Redefine layout, idioma, estilo e sincronia."},
  {L"联网总开关不变，各歌词源恢复默认。", L"聯網總開關不變，各歌詞源恢復預設。", L"Resets sources, keeping your online choice.", L"歌詞ソースを初期化し、通信設定は維持します。", L"출처는 초기화하고 온라인 설정은 유지합니다.", L"Reinicia fuentes y conserva el acceso a la red.", L"Restaura fontes e mantém a opção de rede."},
  {L"取消", L"取消", L"Cancel", L"キャンセル", L"취소", L"Cancelar", L"Cancelar"},
  {L"确认恢复", L"確認恢復", L"Reset", L"リセット", L"초기화", L"Restablecer", L"Restaurar"},
  {L"红色", L"紅色", L"Red", L"赤", L"빨강", L"Rojo", L"Vermelho"},
  {L"绿色", L"綠色", L"Green", L"緑", L"초록", L"Verde", L"Verde"},
  {L"蓝色", L"藍色", L"Blue", L"青", L"파랑", L"Azul", L"Azul"},
  {L"完成", L"完成", L"Done", L"完了", L"완료", L"Listo", L"OK"},
  {L"歌词", L"歌詞", L"Lyrics", L"歌詞", L"가사", L"Letra", L"Letra"},
  {L"外观", L"外觀", L"Style", L"外観", L"스타일", L"Estilo", L"Estilo"},
  {L"播放源", L"播放源", L"Sources", L"再生元", L"소스", L"Fuentes", L"Fontes"},
  {L"更多", L"更多", L"More", L"その他", L"더 보기", L"Más", L"Mais"},
  {L"重启", L"重新啟動", L"Restart", L"再起動", L"다시 시작", L"Reiniciar", L"Reiniciar"},
  {L"重启失败，当前程序仍在运行。", L"無法重新啟動，目前的程式仍在執行。", L"Restart failed. VerseGlide is still running.", L"再起動できませんでした。アプリは引き続き実行中です。", L"다시 시작하지 못했습니다. 앱은 계속 실행 중입니다.", L"No se pudo reiniciar. VerseGlide sigue en ejecución.", L"Não foi possível reiniciar. O VerseGlide continua em execução."},
  {L"退出软件", L"退出軟體", L"Quit", L"終了", L"종료", L"Salir", L"Sair"},
  {L"无法启用右键解锁。歌词仍可操作。", L"無法啟用右鍵解鎖。歌詞仍可操作。", L"Right-click unlock is unavailable. Lyrics remain interactive.", L"右クリック解除を有効にできません。歌詞は操作できます。", L"우클릭 잠금 해제를 사용할 수 없습니다. 가사는 조작할 수 있습니다.", L"No se puede desbloquear con clic derecho. La letra sigue activa.", L"Não é possível destravar com o botão direito. A letra continua interativa."},
  {L"设置面板初始化失败。", L"設定面板初始化失敗。", L"Could not open settings.", L"設定を開けません。", L"설정을 열 수 없습니다.", L"No se pudieron abrir los ajustes.", L"Não foi possível abrir as configurações."},
  {L"无法展开运行组件，请检查本地磁盘空间和文件夹写入权限。", L"無法展開運行組件，請檢查本地磁盤空間和資料夾寫入權限。", L"Could not extract files. Check disk space and folder permissions.", L"展開できません。空き容量と書き込み権限を確認してください。", L"압축 해제 실패. 디스크 공간과 쓰기 권한을 확인하세요.", L"Error al extraer archivos. Comprueba el espacio y los permisos.", L"Erro ao extrair arquivos. Verifique o espaço e as permissões."},
  {L"请在项目目录运行 build.ps1 完成安装。", L"請在專案目錄運行 build.ps1 完成安裝。", L"Run build.ps1 in the project folder.", L"プロジェクト内で build.ps1 を実行してください。", L"프로젝트 폴더에서 build.ps1을 실행하세요.", L"Ejecuta build.ps1 en la carpeta del proyecto.", L"Execute build.ps1 na pasta do projeto."},
  {L"正在连接播放器", L"正在連接播放器", L"Connecting to player", L"接続中", L"연결 중", L"Conectando", L"Conectando"},
  {L"等待播放器", L"等待播放器", L"Waiting for player", L"プレーヤー待ち", L"플레이어 대기 중", L"Esperando reproductor", L"Aguardando reprodutor"},
  {L"等待新曲目", L"等待新曲目", L"Waiting for next track", L"次の曲を待機中", L"다음 곡 대기 중", L"Esperando pista", L"Aguardando faixa"},
  {L"核对本机歌词", L"核對本機歌詞", L"Checking local lyrics", L"歌詞を確認中", L"로컬 가사 확인 중", L"Buscando letra local", L"Buscando letra local"},
  {L"暂无匹配的同步歌词", L"暫無匹配的同步歌詞", L"No synced lyrics found", L"同期歌詞がありません", L"동기화 가사 없음", L"Sin letra sincronizada", L"Sem letra sincronizada"},
  {L"重新连接播放器", L"重新連接播放器", L"Reconnecting", L"再接続中", L"재연결 중", L"Reconectando", L"Reconectando"},
  {L"逐字", L"逐字", L"Word sync", L"単語同期", L"단어별", L"Por palabra", L"Por palavra"},
  {L"逐行", L"逐行", L"Line sync", L"行同期", L"줄별", L"Por línea", L"Por linha"},
  {L"本地文件", L"本地檔案", L"Local file", L"ローカル", L"로컬 파일", L"Archivo local", L"Arquivo local"},
  {L"网易云音乐", L"網易云音樂", L"NetEase", L"NetEase", L"NetEase", L"NetEase", L"NetEase"},
  {L"行", L"行", L"lines", L"行", L"줄", L"líneas", L"linhas"},
  {L"助手启动失败 · 自动重试中 (%08lX)", L"助手啟動失敗 · 自動重試中 (%08lX)", L"Helper failed, retrying (%08lX)", L"起動失敗、再試行中 (%08lX)", L"시작 실패, 재시도 중 (%08lX)", L"Error al iniciar, reintentando (%08lX)", L"Erro ao iniciar, tentando de novo (%08lX)"},
  {L"播放连接已中断 · 正在自动重连 (%08lX)", L"播放連接已中斷 · 正在自動重連 (%08lX)", L"Disconnected, reconnecting (%08lX)", L"切断、再接続中 (%08lX)", L"연결 끊김, 재연결 중 (%08lX)", L"Sin conexión, reconectando (%08lX)", L"Desconectado, reconectando (%08lX)"},
  {L"是否自动查找同步歌词？\n\n优先读取播放器专用歌词目录。网易云音乐播放时优先向网易云查询。缺词时可按文件编号从 GitHub 获取 AMLL 歌词，向网易云音乐发送歌名和歌手，向 LRCLIB 发送歌名、歌手、专辑和时长。\n\n不上传音频或歌词。可在「播放源」单独关闭。选「否」只用本机文件与缓存。", L"是否自動查找同步歌詞？\n\n優先讀取播放器專用歌詞目錄。網易云音樂播放時優先向網易云查詢。缺詞時可按檔案編號從 GitHub 獲取 AMLL 歌詞，向網易云音樂發送歌名和歌手，向 LRCLIB 發送歌名、歌手、專輯和時長。\n\n不上傳音頻或歌詞。可在「播放源」單獨關閉。選「否」只用本機檔案與快取。", L"Look up synced lyrics online?\n\nPlayer folders come first. For NetEase playback we query NetEase first. For missing lyrics, GitHub may receive an AMLL file ID, NetEase the title and artist, and LRCLIB also the album and duration.\n\nNo audio or lyrics are uploaded. Manage providers in Sources. Choose No for local files and cache only.", L"同期歌詞をオンラインで検索しますか？\n\n専用フォルダーを優先し、NetEase 再生時は同サービスを優先します。不足時は GitHub に AMLL ファイル ID、NetEase に曲名と歌手、LRCLIB にはさらにアルバムと曲長を送信します。\n\n音声や歌詞は送信しません。「再生元」で変更できます。「いいえ」はローカルとキャッシュのみです。", L"온라인에서 동기화 가사를 찾을까요?\n\n전용 폴더 우선이며 NetEase 재생 시 해당 서비스를 우선합니다. 가사가 없으면 GitHub에는 AMLL 파일 ID, NetEase에는 곡명과 가수, LRCLIB에는 앨범과 길이까지 전송할 수 있습니다.\n\n오디오와 가사는 전송하지 않습니다. 소스에서 변경하세요. 아니요를 선택하면 로컬 파일과 캐시만 사용합니다.", L"¿Buscar letras sincronizadas en línea?\n\nSe priorizan las carpetas del reproductor y NetEase al usarlo. Si faltan letras, GitHub puede recibir el ID del archivo AMLL, NetEase el título y artista, y LRCLIB también el álbum y la duración.\n\nNo se envían audio ni letras. Configura los servicios en Fuentes. Elige No para usar solo archivos locales y caché.", L"Buscar letras sincronizadas online?\n\nAs pastas do reprodutor têm prioridade e o NetEase é preferido ao usá-lo. Se faltar letra, o GitHub pode receber o ID do arquivo AMLL, o NetEase o título e artista e o LRCLIB também o álbum e duração.\n\nNão enviamos áudio nem letras. Ajuste em Fontes. Escolha Não para usar apenas arquivos locais e cache."},
  {L"浏览器", L"瀏覽器", L"Browser", L"ブラウザー", L"브라우저", L"Navegador", L"Navegador"},
  {L"系统媒体", L"系統媒體", L"System media", L"システムメディア", L"시스템 미디어", L"Multimedia", L"Mídia do sistema"},
  {L"QQ 音乐", L"QQ 音樂", L"QQ Music", L"QQ Music", L"QQ Music", L"QQ Music", L"QQ Music"},
  {L"汽水音乐", L"汽水音樂", L"Soda Music", L"Soda Music", L"Soda Music", L"Soda Music", L"Soda Music"},
  {L"酷狗音乐", L"酷狗音樂", L"KuGou", L"KuGou", L"KuGou", L"KuGou", L"KuGou"},
  {L"酷我音乐", L"酷我音樂", L"Kuwo", L"Kuwo", L"Kuwo", L"Kuwo", L"Kuwo"},
  {L"洛雪音乐", L"洛雪音樂", L"LX Music", L"LX Music", L"LX Music", L"LX Music", L"LX Music"},
  {L"媒体播放器", L"媒體播放器", L"Media Player", L"Media Player", L"Media Player", L"Media Player", L"Media Player"},
 };
 if(current!=Hans)for(auto& row:rows)if(!wcscmp(key,row[0]))return row[current-1];
 return key;
}
// Format only structured status fields. Track names and artists are opaque.
const wchar_t* status(wchar_t* src){
 static wchar_t out[1024];out[0]=0;
 while(*src){
  wchar_t* next=wcsstr(src,L" · ");
  wchar_t* plus=wcsstr(src,L" + ");
  bool joined=plus&&(!next||plus<next);
  if(joined)next=plus;
  if(next)*next=0;
  const wchar_t* word=tr(src);
  wchar_t* tail=wcsrchr(src,L' ');
  if(tail&&(!wcscmp(tail+1,L"行")||!wcscmp(tail+1,L"本地文件"))){
   *tail=0;wcsncat(out,tr(src),1023-wcslen(out));wcsncat(out,L" ",1023-wcslen(out));word=tr(tail+1);
  }
  wcsncat(out,word,1023-wcslen(out));
  if(!next||wcslen(out)>1018)break;
  wcscat(out,joined?L" + ":L" · ");src=next+3;
 }
 return out;
}
}
