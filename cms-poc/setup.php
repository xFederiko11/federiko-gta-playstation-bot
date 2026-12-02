<?php
// Only run by docker exec with a mounted private secret file, never via HTTP.
define('WP_INSTALLING',true);
$s=json_decode(file_get_contents('/run/botx-private/setup.json'),true);
define('WP_SITEURL',$s['base_url']);define('WP_HOME',$s['base_url']);
require '/var/www/html/wp-load.php';require_once ABSPATH.'wp-admin/includes/upgrade.php';
if(!is_blog_installed())wp_install('BOTX local private POC','owner','owner@localhost.invalid',false,'',$s['owner_password']);
update_option('blog_public',0);update_option('permalink_structure','/%postname%/');botx_tables();
foreach(get_posts(['post_type'=>'any','post_status'=>'any','numberposts'=>-1]) as $p)wp_delete_post($p->ID,true);
remove_role('botx_draft_only');add_role('botx_draft_only','BOTX draft only',['read'=>true,'edit_posts'=>true]);
$id=username_exists('botx_drafter')?:wp_create_user('botx_drafter',$s['drafter_password'],'drafter@localhost.invalid');
$u=new WP_User($id);$u->set_role('botx_draft_only');
$pass=WP_Application_Passwords::create_new_application_password($id,['name'=>'local-private-poc']);
file_put_contents('/run/botx-private/api.json',json_encode(['username'=>'botx_drafter','password'=>$pass[0],'uuid'=>$pass[1]['uuid'],'user_id'=>$id]));chmod('/run/botx-private/api.json',0600);
echo json_encode(['wp_version'=>get_bloginfo('version'),'api_role'=>'botx_draft_only','publish_posts'=>user_can($id,'publish_posts'),'edit_others_posts'=>user_can($id,'edit_others_posts'),'upload_files'=>user_can($id,'upload_files')]);
