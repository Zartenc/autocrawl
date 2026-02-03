import axios from "axios";

export interface FieldDef {
  name: string;
  description: string;
  example: string;
}

export interface CrawlRequest {
  url: string;
  fields: FieldDef[];
}

export interface CrawlResponse {
  success: boolean;
  message: string;
  data: Record<string, any>[];
  download_url: string;
}

export async function submitCrawl(req: CrawlRequest): Promise<CrawlResponse> {
  const { data } = await axios.post<CrawlResponse>("/api/crawl", req);
  return data;
}
