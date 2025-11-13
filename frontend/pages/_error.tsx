import { NextPageContext } from "next";
import Error from "next/error";

type ContextOrProps = {
  req?: NextPageContext["req"];
  res?: NextPageContext["res"];
  err?: NextPageContext["err"] | string;
  pathname?: string;
  statusCode?: number;
};

type CustomErrorComponentProps = {
  statusCode: number;
};

const CustomErrorComponent = (props: CustomErrorComponentProps) => {
  return <Error statusCode={props.statusCode} />;
};

CustomErrorComponent.getInitialProps = async (
  contextData: ContextOrProps & NextPageContext,
) => {
  // This will contain the status code of the response
  return Error.getInitialProps(contextData);
};

export default CustomErrorComponent;
