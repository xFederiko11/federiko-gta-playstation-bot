<?php
/** Plugin Name: BOTX local-only draft POC */
if (!defined('ABSPATH')) exit;
// Defense in depth: no outgoing HTTP, emails, cron publication or application updates.
add_filter('pre_http_request', fn()=>new WP_Error('offline_poc','Offline private POC'), PHP_INT_MAX);
add_filter('pre_wp_mail', fn()=>false);
add_filter('automatic_updater_disabled', '__return_true');
add_filter('wp_is_application_passwords_available', '__return_true'); // loopback container only
add_filter('wp_sitemaps_enabled', '__return_false');
add_filter('xmlrpc_enabled', '__return_false');
add_filter('wp_insert_post_data', function($d) {
 if (($d['post_type']??'')==='post' && ($d['post_status']??'')!=='auto-draft') $d['post_status']='draft';
 return $d;
},PHP_INT_MAX);
add_filter('rest_pre_insert_post', function($p,$r) {
 if ($r->has_param('status') && $r['status']!=='draft') return new WP_Error('draft_only','Drafts only',['status'=>403]);
 return $p;
},PHP_INT_MAX,2);
add_action('init',function(){
 if (defined('WP_CLI') || PHP_SAPI==='cli') return;
 $path=parse_url($_SERVER['REQUEST_URI']??'/',PHP_URL_PATH);
 if ($path==='/wp-login.php') return;
 // REST authentication (including application passwords) runs before this guard.
 if (str_starts_with($path,'/wp-json/') || isset($_GET['rest_route'])) return;
 if (!is_user_logged_in()) {status_header(401);header('X-Robots-Tag: noindex, nofollow');exit('Private local POC');}
},0);
add_filter('rest_authentication_errors',function($result){
 if (is_wp_error($result)) return $result;
 return is_user_logged_in() ? $result : new WP_Error('private_poc','Authentication required',['status'=>401]);
},PHP_INT_MAX);
add_filter('rest_pre_dispatch',function($result,$server,$r){
 if (wp_get_current_user()->user_login==='botx_drafter' && !in_array($r->get_method(),['GET','HEAD','OPTIONS'],true) && !str_starts_with($r->get_route(),'/botx/v1/drafts'))
  return new WP_Error('draft_adapter_only','Use the draft adapter',['status'=>403]);
 return $result;
},10,3);
function botx_tables(){
 global $wpdb;
 $wpdb->query("CREATE TABLE IF NOT EXISTS {$wpdb->prefix}botx_drafts (project varchar(64) NOT NULL, content_id varchar(120) NOT NULL, post_id bigint unsigned NULL DEFAULT NULL, server_revision bigint unsigned NOT NULL DEFAULT 0, payload longtext NOT NULL, PRIMARY KEY(project,content_id), UNIQUE KEY post_id(post_id)) ENGINE=InnoDB");
 $wpdb->query("CREATE TABLE IF NOT EXISTS {$wpdb->prefix}botx_ops (project varchar(64) NOT NULL, content_id varchar(120) NOT NULL, revision_id varchar(100) NOT NULL, payload_sha256 char(64) NOT NULL, PRIMARY KEY(project,content_id,revision_id)) ENGINE=InnoDB");
}
function botx_json($v){return json_encode($v,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_UNESCAPED_LINE_TERMINATORS);}
function botx_hash($v){return hash('sha256',botx_json($v));}
function botx_error($code,$status=409){return new WP_Error($code,$code,['status'=>$status]);}
function botx_render_blocks($blocks){
 $out='';
 foreach($blocks as $b){
  if (!is_array($b)||array_keys($b)!==['type','text']||!in_array($b['type'],['paragraph','heading'],true)||!is_string($b['text'])) throw new Exception('invalid_block');
  $tag=$b['type']==='heading'?'h2':'p';$type=$b['type'];
  $out.="<!-- wp:$type --><$tag>".esc_html($b['text'])."</$tag><!-- /wp:$type -->\n";
 }
 return $out;
}
function botx_result($row){
 $post=get_post($row['post_id']);$p=json_decode($row['payload'],true);
 return ['cms_id'=>(int)$row['post_id'],'content_id'=>$row['content_id'],'revision_id'=>$p['revision_id'],'stored_payload_sha256'=>botx_hash($p),
 'status'=>$post->post_status,'server_revision'=>(int)$row['server_revision'],'timestamp_utc'=>$post->post_modified_gmt,
 'legacy_path'=>$p['legacy_path'],'preview_url'=>home_url('/?p='.$post->ID.'&preview=true'),
 'actual_content_sha256'=>hash('sha256',$post->post_content),'title'=>$post->post_title,'content'=>$post->post_content,'payload'=>$p];
}
function botx_read($r){
 global $wpdb;
 $row=$wpdb->get_row($wpdb->prepare("SELECT * FROM {$wpdb->prefix}botx_drafts WHERE project=%s AND content_id=%s",'gta-vi-italia',$r['id']),ARRAY_A);
 return $row?botx_result($row):botx_error('not_found',404);
}
function botx_write($r){
 global $wpdb;
 $p=$r->get_json_params();
 $keys=['project','content_id','revision_id','source_sha256','expected_revision','legacy_path','type','title','summary','blocks','sources','editorial','requested_status'];
 if (!is_array($p)||array_keys($p)!==$keys||$p['project']!=='gta-vi-italia'||$p['requested_status']!=='draft'||!is_int($p['expected_revision'])||!preg_match('~^/gta-6/[a-z0-9/-]+/$~D',$p['legacy_path'])) return botx_error('invalid_draft_contract',400);
 foreach(['content_id','revision_id'] as $key) if (!preg_match('/^[a-z0-9-]{1,100}$/D',$p[$key])) return botx_error('invalid_id',400);
 if (!preg_match('/^[a-f0-9]{64}$/D',$p['source_sha256'])||!is_string($p['title'])||!is_string($p['summary'])||!is_array($p['blocks']))return botx_error('invalid_content',400);
 // No attachment/download/player endpoint exists: only source reference strings.
 foreach($p['sources'] as $url) if (!is_string($url)||!preg_match('~^https://[^\s]+$~D',$url))return botx_error('invalid_reference',400);
 try{$content=botx_render_blocks($p['blocks']);}catch(Throwable $e){return botx_error('invalid_blocks',400);}
 $hash=botx_hash($p);$wpdb->query('START TRANSACTION');
 try{
  // Composite PK/row lock serializes competing deliveries and human updates.
  $wpdb->query($wpdb->prepare("INSERT INTO {$wpdb->prefix}botx_drafts(project,content_id,payload) VALUES(%s,%s,'{}') ON DUPLICATE KEY UPDATE project=VALUES(project)",$p['project'],$p['content_id']));
  $row=$wpdb->get_row($wpdb->prepare("SELECT * FROM {$wpdb->prefix}botx_drafts WHERE project=%s AND content_id=%s FOR UPDATE",$p['project'],$p['content_id']),ARRAY_A);
  if (!$row)throw new Exception('storage_error');
  $op=$wpdb->get_var($wpdb->prepare("SELECT payload_sha256 FROM {$wpdb->prefix}botx_ops WHERE project=%s AND content_id=%s AND revision_id=%s",$p['project'],$p['content_id'],$p['revision_id']));
  if ($op){$wpdb->query('ROLLBACK');return hash_equals($op,$hash)?botx_result($row):botx_error('revision_payload_conflict');}
  if ((int)$row['server_revision']!==$p['expected_revision']){$wpdb->query('ROLLBACK');return botx_error('human_or_revision_conflict');}
  $GLOBALS['botx_applying']=true;
  $id=wp_insert_post(wp_slash(['ID'=>(int)$row['post_id'],'post_type'=>'post','post_author'=>get_current_user_id(),'post_status'=>'draft','post_title'=>$p['title'],'post_excerpt'=>$p['summary'],'post_content'=>$content]),true);
  $GLOBALS['botx_applying']=false;
  if(is_wp_error($id)||!$id)throw new Exception('post_error');
  clean_post_cache($id);$post=get_post($id);
  if ($post->post_content!==$content||$post->post_title!==$p['title']||$post->post_status!=='draft')throw new Exception('sanitization_changed_content');
  $n=(int)$row['server_revision']+1;
  if(false===$wpdb->query($wpdb->prepare("UPDATE {$wpdb->prefix}botx_drafts SET post_id=%d,server_revision=%d,payload=%s WHERE project=%s AND content_id=%s",$id,$n,botx_json($p),$p['project'],$p['content_id'])))throw new Exception('storage_error');
  if(false===$wpdb->query($wpdb->prepare("INSERT INTO {$wpdb->prefix}botx_ops VALUES(%s,%s,%s,%s)",$p['project'],$p['content_id'],$p['revision_id'],$hash)))throw new Exception('storage_error');
  $wpdb->query('COMMIT');$row['post_id']=$id;$row['server_revision']=$n;$row['payload']=botx_json($p);return botx_result($row);
 }catch(Throwable $e){$GLOBALS['botx_applying']=false;$wpdb->query('ROLLBACK');return botx_error('transaction_failed',500);}
}
// Acquire the SAME row lock before WordPress writes a human edit, and retain it
// until save_post increments the revision. No window between edit and revision.
add_filter('wp_insert_post_data',function($data,$postarr){
 global $wpdb;
 if(!empty($GLOBALS['botx_applying'])||empty($postarr['ID']))return $data;
 $id=(int)$postarr['ID'];
 if($wpdb->get_var($wpdb->prepare("SELECT post_id FROM {$wpdb->prefix}botx_drafts WHERE post_id=%d",$id))){
  $wpdb->query('START TRANSACTION');$wpdb->get_row($wpdb->prepare("SELECT * FROM {$wpdb->prefix}botx_drafts WHERE post_id=%d FOR UPDATE",$id));$GLOBALS['botx_human_lock']=$id;
 }
 return $data;
},PHP_INT_MAX,2);
add_action('save_post_post',function($id){
 global $wpdb;
 if(($GLOBALS['botx_human_lock']??null)===$id){$wpdb->query($wpdb->prepare("UPDATE {$wpdb->prefix}botx_drafts SET server_revision=server_revision+1 WHERE post_id=%d",$id));$wpdb->query('COMMIT');unset($GLOBALS['botx_human_lock']);}
},PHP_INT_MAX);
add_action('rest_api_init',function(){
 $permission=fn()=>current_user_can('edit_posts')?true:botx_error('draft_permission_required',403);
 register_rest_route('botx/v1','/drafts',['methods'=>'POST','callback'=>'botx_write','permission_callback'=>$permission]);
 register_rest_route('botx/v1','/drafts/(?P<id>[a-z0-9-]+)',['methods'=>'GET','callback'=>'botx_read','permission_callback'=>$permission]);
});
// Simple private preview, no third-party media, scripts, fonts or telemetry.
add_action('template_redirect',function(){
 if(!is_user_logged_in())return;
 global $wpdb;
 header('X-Robots-Tag: noindex, nofollow');header("Content-Security-Policy: default-src 'self'; img-src 'none'; media-src 'none'; frame-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'");
 $rows=$wpdb->get_results("SELECT * FROM {$wpdb->prefix}botx_drafts WHERE post_id>0 ORDER BY content_id",ARRAY_A);
 $path=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);$selected=null;
 foreach($rows as $row){$p=json_decode($row['payload'],true);if($p['legacy_path']===$path||(isset($_GET['p'])&&(int)$_GET['p']===(int)$row['post_id']))$selected=$row;}
 if($path!=='/'&&!$selected)return;
 status_header(200);echo '<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>GTA VI Italia · prova privata</title><link rel="canonical" href="'.esc_url(home_url($path)).'"><style>body{font:18px/1.65 system-ui;margin:0;color:#171c26;background:#fff}main,header{max-width:760px;margin:auto;padding:20px}a{color:#0645ad;overflow-wrap:anywhere}button,input,a.nav{font:inherit;min-height:44px;display:inline-block;padding:8px;box-sizing:border-box}input{max-width:100%}:focus-visible{outline:3px solid #0645ad;outline-offset:3px}h1{font-size:clamp(1.7rem,6vw,2.4rem);line-height:1.2;overflow-wrap:anywhere}p,h2{overflow-wrap:anywhere}.meta{font-size:14px}nav{display:flex;flex-wrap:wrap;gap:8px}article{margin-top:24px}*{box-sizing:border-box}</style><header><strong>GTA VI Italia · Bozze private</strong><nav><a class="nav" href="/">Home</a><a class="nav" href="/wp-admin/edit.php">Modifica bozze</a></nav></header><main>';
 if($selected){$post=get_post($selected['post_id']);$p=json_decode($selected['payload'],true);echo '<article><h1>'.esc_html($post->post_title).'</h1><p>'.esc_html($post->post_excerpt).'</p><p class="meta">Bozza privata · revisione '.(int)$selected['server_revision'].' · percorso originale '.esc_html($p['legacy_path']).'</p>'.do_blocks($post->post_content).'<h2>Fonti e approfondimenti</h2><ul>';foreach($p['sources'] as $source)echo '<li><a href="'.esc_url($source).'">'.esc_html($source).'</a></li>';echo '</ul></article>';
 }else{echo '<h1>Trova una guida utile</h1><form><label for="q">Cerca tra le quattro bozze</label><br><input id="q" name="q" type="search"><button>Cerca</button></form><nav><a class="nav" href="/?q=auto">Inizia</a><a class="nav" href="/?q=auto">Auto e garage</a><a class="nav" href="/?q=trofeo">Trofei</a><a class="nav" href="/?q=patch">Ultime novità</a></nav>';foreach($rows as $row){$p=json_decode($row['payload'],true);$post=get_post($row['post_id']);if(!empty($_GET['q'])&&stripos($post->post_title.' '.$post->post_content,sanitize_text_field($_GET['q']))===false)continue;echo '<article><span class="meta">'.esc_html($p['type']).' · Bozza</span><h2><a href="'.esc_url($p['legacy_path']).'">'.esc_html($post->post_title).'</a></h2><p>'.esc_html($post->post_excerpt).'</p></article>';}}
 echo '</main></html>';exit;
});
