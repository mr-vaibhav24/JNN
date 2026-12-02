import { SurveyView } from "./view";

export default async function SurveyPage({ params }: { params: Promise<{ slug: string }> }) {
  const slug = (await params).slug;
  return <SurveyView key={slug} slug={slug} />;
}
