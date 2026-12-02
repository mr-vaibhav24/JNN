import { ApproveView } from "./view";

export default async function ApprovePage({ params }: { params: Promise<{ token: string }> }) {
  return <ApproveView token={(await params).token} />;
}
