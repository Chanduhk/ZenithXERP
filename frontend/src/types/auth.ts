export interface Token {
  access_token: string;
  token_type: string;
}

export interface ApiUser {
  id: string;
  username: string;
  email?: string;
  full_name?: string;
  is_active: boolean;
}
