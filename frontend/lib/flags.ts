export type RuntimeFlag = {name:string;description:string;environment_enabled:boolean;database_enabled:boolean;effective:boolean;updated_at:string|null;actor_label:string|null};
export type FlagEvent = {id:number;flag:string;old_value:boolean;new_value:boolean;reason:string;actor_label:string;created_at:string};
export type FlagsResponse = {flags:RuntimeFlag[];read_only_mode:boolean;events:FlagEvent[];changed?:boolean};
export function validFlagReason(value:string){return value.trim().length>0 && value.length<=200;}
export function flagLocked(flag:RuntimeFlag){return !flag.environment_enabled;}
export function sampleFlags():FlagsResponse{return {read_only_mode:false,events:[],flags:[
 ['signups','Provision new application accounts.'],['link_creation','Create links and validate imports.'],['llm','Model calls; heuristic checks remain active.'],['bulk_import','Validate and create CSV imports.'],['password_links_set','Set or change passwords; removal and unlock remain available.'],
].map(([name,description])=>({name,description,environment_enabled:name!=='llm',database_enabled:true,effective:name!=='llm',updated_at:null,actor_label:null}))};}
